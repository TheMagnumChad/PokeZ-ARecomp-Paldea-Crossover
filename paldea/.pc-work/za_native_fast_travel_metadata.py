"""Compare the two retained stock Z-A map travel destinations with sealed read evidence."""

from collections import defaultdict
import json
from math import hypot, isfinite
import re
import struct

from verify_violet_academy_party_persistence import launcher_contract, prefixes
from violet_scene_stage import source_stamp
from za_native_hotel_save_location_token import CONTROLS as HOTEL_SAVES, headers, reviewed_control, small_payload
from za_native_hotel_saved_pose_compare import SAVE_SIZE, location_key, sealed_mains
from za_native_scene_delivery import QA
from za_native_station_third_consent_trace import archive_ranges, history
from za_native_trace_packs import INPUT, load_archive_index


HOTEL = 'supplied-hotel-travel-01'
STATION = 'supplied-station-travel-01'
CAPTURES = (2190, 2770, 3090, 3750)
CONTROLS = {
    HOTEL: (
        '8883c4df7d0f847bc613037080ae4e63c0313c10594b3f60ddaec80173584b1d',
        'aca3133f2d3902e43c2600b9b5f9fdddda3475297011d7fe9f0dc72adea70a0a',
        'e35da0d13029646d2801ba62bcdeeca7fce19ee09f9a4a7266545ea7db35bcf2', 2086,
        dict(zip(CAPTURES, (
            '194b301519efb6a25fffd7f86f443a78de9669302b581be947b54b737133878a',
            '8d4a73f6fd87aab4d431460fbd8c7299f9610eba8fa30a0c46114d7209cbf467',
            '85cc078b574344e6de495b0ba8197105b1117673676c33a3ee03a8b491e0d132',
            'efab5852a9f5745b36d453e7c5f8db1080523f598e1bac8cd2cdcef38c9a8ab2'), strict=True)),
        '5f6c3c16cfc90fc6227bd0747b886c036a85a5923ed977c6c3391da333cfc066',
    ),
    STATION: (
        '18a3c2a04239d588deaff49f277515eae18a0ba07de79598b5a4a72d4a8397ec',
        'd15b2e3b2a8867489aec82210b3c68166f662a50124278fdb7c394464062dbd0',
        '663897055728ce944ad649cb5bd69b66607777092a14613f7a6ed59d4168a86a', 2224,
        dict(zip(CAPTURES, (
            '599754a3af934fa0981e70fcf368638c4ec3b98642e8f6bacd7fae27a6f92900',
            'a980abbbbb9aee67ca60faed8caf49ff9395575aa62820120cf042d6d17b46d6',
            'fa6999e49b83a9d6c6ca13219953369c47ef9ee53cdd9bd621f1dca36a151cc7',
            '2aea84eb0db3c89b8390149892d4ca64615317dd76c1a35bfb49657c8f3783bc'), strict=True)),
        'a1e419932bfb7880d95c8655d4e1760edead7048a2ac40694b9c0f4ffe14e5e6',
    ),
}
TRAVEL_LIKE = re.compile(r'(?:travel|warp|flyspot|map[_-]?(?:data|info|area|location|system|icon)|landmark|location[_-]?data)', re.I)
TRANSPORT_EXTENSIONS = {'.tbl', '.trscn', '.trins', '.trsot', '.trdat', '.trbtl', '.trwpt', '.bin', '.json'}
MAX_MATCHES = 40


def check_inputs(hotel, station):
    ignored = {'label', 'input', 'capture_frames'}
    subtract = {'2380:DOWN:10', '2480:DOWN:10'}
    left = hotel['input'].split(',')
    if ({k: v for k, v in hotel.items() if k not in ignored} !=
            {k: v for k, v in station.items() if k not in ignored}
            or [step for step in left if step not in subtract] != station['input'].split(',')
            or len(left) - len(station['input'].split(',')) != len(subtract)
            or not station['input'].endswith(',2680:A:10,3010:A:10')
            or hotel['supplied_save_seed'] != 'lumiose-open-01'):
        raise ValueError('The two stock travel choices are not the exact matched input pair')


def whole_reads(starts, names, reads):
    known = {(start, stop): name for start, stop, name in zip(starts, starts[1:], names) if name}
    result = defaultdict(list)
    for ordinal, at, stop, ms in reads:
        name = known.get((at, stop))
        if name:
            result[name].append((ordinal, ms, stop - at))
    return result


def matching_resources(views, cuts):
    candidate_paths = set(views[HOTEL]) | set(views[STATION])
    exact = []
    for name in sorted(candidate_paths):
        leaf = name.removesuffix('.trpak').rsplit('/', 1)[-1]
        ext = '.' + leaf.rsplit('.', 1)[-1]
        if ext not in TRANSPORT_EXTENSIONS or not TRAVEL_LIKE.search(leaf):
            continue
        row = {}
        for label, packs in views.items():
            first = next(iter(packs.get(name, ())), None)
            if first is None:
                continue
            ordinal, ms, width = first
            boundaries = cuts[label]
            started = next((frame for frame in CAPTURES if ms <= boundaries[frame]), None)
            row[label] = {'first_whole_read_ordinal': ordinal, 'ms_since_trace_start': ms,
                          'capture_upper_cut_approximate': started, 'pack_bytes': width}
        if row:
            exact.append({'owner': name, 'first_delivery': row})
    if len(exact) > MAX_MATCHES:
        raise ValueError('The bounded travel catalogue family check matched too many owners')
    return exact


def compare_native_autosaves():
    contract = launcher_contract()
    inputs = [reviewed_control(index, row) for index, row in enumerate(HOTEL_SAVES)]
    controls = list(sealed_mains(inputs, expected_size=SAVE_SIZE))
    key = location_key(controls, contract)
    retained = [(QA / label / 'save/save_0/main', values[-1]) for label, values in CONTROLS.items()]
    mains = tuple(sealed_mains(retained, expected_size=SAVE_SIZE))
    spans = [headers(raw, contract)[1].get(key) for raw in mains]
    if any(row is None or (row.kind, row.subtype, row.width) != (4, None, 112) for row in spans):
        raise ValueError('The stock travel saves do not have the same pinned area-record shape')
    left, right = (small_payload(raw, key, span, contract[0]) for raw, span in zip(mains, spans, strict=True))
    positions = [tuple(struct.unpack_from('<f', value, offset)[0] for offset in (36, 40)) for value in (left, right)]
    if not all(isfinite(value) for row in positions for value in row):
        raise ValueError('The known position words are not finite')
    return {'same_nine_byte_prefix': left[:9] == right[:9],
            'same_whole_location_record': left == right,
            'identical_ordered_party_prefixes': prefixes(mains[0], contract) == prefixes(mains[1], contract),
            'position_candidate_pair_distance': round(hypot(*(a - b for a, b in zip(*positions, strict=True))), 6),
            'raw_save_payloads_written': 0, 'native_durable_selector_verified': False}


def main():
    controls, traces, cuts = {}, {}, {}
    for label, record in CONTROLS.items():
        control, trace, boundary = history(label, record[:-1], authored_prefix='unified-za-')
        if sorted(boundary.values()) != list(boundary.values()) or any(ms <= 0 for ms in boundary.values()):
            raise ValueError('The reviewed capture save-time cuts changed')
        controls[label], traces[label], cuts[label] = control, archive_ranges(trace), boundary
    check_inputs(controls[HOTEL], controls[STATION])
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    starts, names, size, _ = load_archive_index(image)
    if any(stop > size for trace in traces.values() for _, _, stop, _ in trace) or stamp != source_stamp(image):
        raise ValueError('The exact archive extent changed')
    views = {label: whole_reads(starts, names, trace) for label, trace in traces.items()}
    travel_rows = matching_resources(views, cuts)
    result = {'same_confirm_frame': 3010,
              'reviewed_choices': {HOTEL: 'Hotel Z', STATION: 'Gare de Lumiose'},
              'capture_cuts_use_approximate_clock': True, 'approximate_capture_cuts_ms': cuts,
              'typed_name_whole_owner_candidates': travel_rows,
              'whole_named_owner_count': {label: len(packs) for label, packs in views.items()},
              'pack_payloads_opened': 0, 'verified_independent_regions': False}
    print(json.dumps(result | {'native_autosaves': compare_native_autosaves()}, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
