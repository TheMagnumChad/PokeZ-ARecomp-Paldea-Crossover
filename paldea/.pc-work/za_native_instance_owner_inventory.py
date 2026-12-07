"""Identify the three existing Z-A .trins owner intervals without opening pack bodies."""

from hashlib import sha256
import json

from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_field_placement import PACK as PASSAGE
from za_native_hotel_transition_trace import require_entry_anchor
from za_native_scene_delivery import contiguous_coverage
from za_native_station_profile_diff import bounded_bytes
from za_native_station_third_consent_trace import archive_ranges, history
from za_native_trace_packs import INPUT, PRIVATE, load_archive_index


LAYOUT_SHA = '692ceeb98574dc84635ce01ec595d4feaefc2f53b308ab069340277a5098570e'
PASSAGE_SHA = 'd706da6e42356ed646033fa73aefb89a1d48efc914c7e7cdbe8d668203ce4bc5'
GRAPHICS_PATH = 'world/ik_scene/parts/t4_graphics_setting_/t4_graphics_setting_0.trscn'
GRAPHICS_OWNER = 'arc/worldik_scenepartst4_graphics_setting_t4_graphics_setting_0.trscn.trpak'
STATION, EXTERIOR = 'station-exit-02', 'station-exit-03'
HOTEL_OUT, HOTEL_IN = 'supplied-hotel-travel-01', 'supplied-hotel-enter-01'
TRACES = {
    STATION: ('940aadaacd687bd07eb86c3368ec34b632dad800844f783361d542c6c196a799',
              '199dd02f530b3a8965ec57fbe1f98d4335087dbab77b931eaa48ef774922fc06',
              'db434218af5eb3d550ab4d7c83d56a45362e32b6f5c4d15dff58dd0584b08051', 1132,
              {3920: '325cb8f011d939123b38bb248672a579b9d3d693b2d9785fe0278c5e2a912b00'}),
    EXTERIOR: ('758fdd976f7d520d27f2416d5487e0697e9c8f906f2cde06ae213910b0abbd2e',
               'e2400434231379fd7e7247343965fe53ddaa4072a016464d80f1a3e6e57d1244',
               '49061e4c59f95027c4ea0e7c9691e9db74874ef1d6972e61d9224ab7fd0b2580', 1904,
               {4280: 'a3372457948f9228f22656a7935206f82e5e2cc717ac09456bd6cccb69e5210d'}),
    HOTEL_OUT: ('8883c4df7d0f847bc613037080ae4e63c0313c10594b3f60ddaec80173584b1d',
                'aca3133f2d3902e43c2600b9b5f9fdddda3475297011d7fe9f0dc72adea70a0a',
                'e35da0d13029646d2801ba62bcdeeca7fce19ee09f9a4a7266545ea7db35bcf2', 2086,
                {4220: '8dee2d83f5a3ba2bae57452fd7eafff230fe6fbf39a3ced13b798b48e26a3ac9'}),
    HOTEL_IN: ('93480a8253e6b153ea06d3cb2e22c8f62f1a54ef342b2f865e655c862d3c822e',
               'a01640450b78efbbe2564e079686ea39ce314b17bb489d30b673e4843cd06dd5',
               'e881f2cadb5e330a83a0505ba4047f7c6313c5fa162b4ef1d7257f4def32b964', 2344,
               {4960: '2148a76b291a23c54ff92e2419e91ffe8df3113a737b78ff27f85526d239394b'}),
}


def pinned(path, expected):
    raw = bounded_bytes(path, 128 << 10)
    if sha256(raw).hexdigest() != expected:
        raise ValueError('The exact retained Z-A resource proof changed')
    return json.loads(raw)


def catalogue_proof():
    original = pinned(INPUT / 'world-resource-layout-05.json', LAYOUT_SHA)
    layout = original['titles']['za']
    settings = layout['picked_setting']
    if (not original['offline'] or not original['sources_unchanged'] or layout['packs_by_type']['.trins'] != 3
            or (settings['private_pack_name'], settings['private_file_path'], settings['private_member_hash'],
                settings['catalogue_role'], settings['exact_main_member_hash_match']) !=
            (GRAPHICS_OWNER, GRAPHICS_PATH, 'defc5156ea1e3554', 'area_setting_candidate', True)):
        raise ValueError('The previous exact three-owner and area-setting evidence changed')
    placement = pinned(PRIVATE / 'runs/paldea-unified-za-field-placement-02/child.log', PASSAGE_SHA)
    if (placement['pack'], placement['pack_offset'], placement['pack_bytes'], placement['member_count'],
            placement['identity_mode'], placement['runtime_placement_active_verified']) != (
            PASSAGE, 445_375_216, 77_024, 10, 'exact_member_keys', False):
        raise ValueError('The exact station passage placement evidence changed')
    return layout['archive_pack_count']


def coverage(reads, start, stop):
    hits = [(i, lo, hi, ms) for i, lo, hi, ms in reads if lo < stop and start < hi]
    whole = [(i, ms) for i, lo, hi, ms in hits if (lo, hi) == (start, stop)]
    covered = contiguous_coverage((lo - start, hi - start) for _, lo, hi, _ in hits if start <= lo < hi <= stop)
    return {'overlap_count': len(hits), 'contained_prefix_bytes': covered, 'complete_contained_coverage': covered == stop - start,
            'whole_exact_request_count': len(whole), 'whole_exact_request_ordinals_and_ms': whole[:8]}


def inventory(starts, names, archive_size, expected_count, traces):
    if len(names) != expected_count or any(name is None for name in names):
        raise ValueError('The named Z-A pack directory changed from the retained proof')
    selected = [(name, starts[i], starts[i + 1]) for i, name in enumerate(names)
                if name.endswith('.trins.trpak') or name == GRAPHICS_OWNER]
    if len(selected) != 4 or {PASSAGE, GRAPHICS_OWNER} - {row[0] for row in selected}:
        raise ValueError('Expected only the three witnessed .trins owners and the known graphics owner')
    if any(stop > archive_size for reads in traces.values() for _, _, stop, _ in reads):
        raise ValueError('A retained archive read exceeded the known source extent')
    require_entry_anchor(starts, names, traces[HOTEL_IN], traces[HOTEL_OUT])
    rows = {}
    for name, start, end in selected:
        rows[name] = {'pack': name, 'archive_relative_start': start, 'archive_bytes': end - start,
                      'retained_trace_coverage': {run: coverage(reads, start, end) for run, reads in traces.items()}}
    passage = rows[PASSAGE]
    proof = passage['retained_trace_coverage']
    if ((passage['archive_relative_start'], passage['archive_bytes']) != (445_375_216, 77_024)
            or proof[STATION]['whole_exact_request_ordinals_and_ms'] != [(810, 18060)]
            or proof[EXTERIOR]['whole_exact_request_ordinals_and_ms'] != [(809, 18107)]
            or proof[HOTEL_OUT]['overlap_count'] or proof[HOTEL_IN]['overlap_count']):
        raise ValueError('The prior exact station placement interval or coverage changed')
    setting = dict(rows.pop(GRAPHICS_OWNER), known_exact_member=GRAPHICS_PATH, prior_role='area_setting_candidate')
    return {'instance_extension_owner_inventory': list(rows.values()), 'separate_known_graphics_setting': setting}


def main():
    count = catalogue_proof()
    traces = {name: archive_ranges(history(name, expected, authored_prefix='unified-za-')[1])
              for name, expected in TRACES.items()}
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected the private offline staged input receipt')
    image = INPUT / 'za/romfs.bin'
    before = source_stamp(image)
    starts, names, archive_size, _ = load_archive_index(image)
    result = inventory(starts, names, archive_size, count, traces)
    if source_stamp(image) != before:
        raise ValueError('The offline source changed during the index-only join')
    print(json.dumps({**result, 'pack_payloads_opened': 0, 'active_instance_or_region_registration_verified': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
