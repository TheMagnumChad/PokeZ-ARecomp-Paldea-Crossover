"""Name only the three exact storage ranges shared by two ordinary native dawn captures."""

from argparse import ArgumentParser
from bisect import bisect_left
import json

from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_station_third_consent_trace import archive_ranges, history
from za_native_trace_packs import INPUT, load_archive_index


EXTERIOR, ROYALE = 'stock-wild-gate-forward-load-01', 'stock-royale-save-load-01'
HISTORIES = {
    EXTERIOR: ('b4d8286b99cb3d487f4c2b6d45bda3e5f81db23a7e63facf75d20113fd7b7456',
               '80f22e7b4528634242cdfc5ac8d6ee5f6532e8197db47c46a1093a44039e41ad',
               '100c7257d8a98b29ed60220c5c10542e986d11ab6fda9ea676a58dad62824ab7', 1972,
               {2180: 'cde2effa1bc3941d9a53c59a92ec85504d9096128c35896261b4dc2c36b80583',
                2480: 'ef7f30fa39e035cceddf5c13ea5135b1d402cc54e4478053acb6318e28e1cfc4'}),
    ROYALE: ('1fa7c4ac4f5bb8fdf3cf0ccc767afbd5fbb30f62dce2ded8baa326d2b1f158b5',
             'c7b6b10407b0eafe931433e272b4c7b5ca6e136d4393689ca4bf6fe117d398d7',
             '430af01497e42d66beb67b2229f3ffb6b4a84706623edf15966adc17b98840bc', 2044,
             {2090: '4ec5bcbb61adb9a5f51effede539a90d1dc8a337b8d8c8508f9ee0e796313103',
              2420: '04296de469ca718f27e0b76970b465bdc9384c7764075bd0378a2bb1019d8882'}),
}
ENDPOINTS = {EXTERIOR: (2180, 2480, 40305, 45468), ROYALE: (2090, 2420, 38837, 44510)}
SHARED = ((0x33DA6B60, 0x1DA0), (0x8CEA4170, 0x2D0), (0x95D199A0, 0x1E50))
HITS = {EXTERIOR: ((1679, 41241), (1680, 41258), (1681, 41274)),
        ROYALE: ((1712, 42724), (1713, 42740), (1714, 42757))}


def new_reads(rows, start, finish):
    earlier = [(lo, hi) for _, lo, hi, ms in rows if ms < start]
    earlier_exact = set(earlier)
    fresh = {}
    for ordinal, lo, hi, ms in rows:
        if start <= ms <= finish and (lo, hi) not in earlier_exact:
            fresh.setdefault((lo, hi - lo), (ordinal, ms))
    return fresh, earlier


def admitted():
    selected, prior = {}, {}
    for run, expected in HISTORIES.items():
        control, rows, cuts = history(run, expected, authored_prefix='unified-za-')
        start_frame, finish_frame, start, finish = ENDPOINTS[run]
        if control['input'] != '900:A:10' or (cuts[start_frame], cuts[finish_frame]) != (start, finish):
            raise ValueError('The exact A-only ordinary dawn bracket changed')
        selected[run], prior[run] = new_reads(archive_ranges(rows), start, finish)
        if len(selected[run]) != 4 or tuple(selected[run].get(key) for key in SHARED) != HITS[run]:
            raise ValueError('The exact three retained shared dawn intervals changed')
    if (selected[EXTERIOR].keys() & selected[ROYALE].keys()) != set(SHARED):
        raise ValueError('The exact two independent ordinary dawn ranges no longer match')
    return prior


def exact_owner(starts, names, at, width):
    i = bisect_left(starts, at)
    if 0 <= i < len(names) and starts[i] == at and starts[i + 1] == at + width and names[i]:
        return names[i]
    return None


def role(owner):
    if owner is None:
        return 'whole_named_owner_unverified'
    if owner.endswith('.trtml.trpak'):
        return 'timeline_candidate_by_typed_catalogue_suffix'
    if owner.endswith('.trscn.trpak'):
        return 'scene_candidate_by_typed_catalogue_suffix'
    if owner.endswith('.tbl.trpak'):
        return 'message_table_candidate_by_typed_catalogue_suffix'
    return 'other_indexed_resource'


def probe():
    prior = admitted()
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected the exact prepared local 2.0.2 sources')
    image = INPUT / 'za/romfs.bin'
    before = source_stamp(image)
    starts, names, size, _ = load_archive_index(image)
    if source_stamp(image) != before or any(not 0 <= at < at + width <= size for at, width in SHARED):
        raise ValueError('The exact prepared stock archive metadata changed or exceeds its span')
    matched = []
    for i, (at, width) in enumerate(SHARED):
        owner = exact_owner(starts, names, at, width)
        matched.append({'archive_offset': at, 'range_bytes': width, 'whole_named_archived_owner': owner,
                        'indexed_resource_candidate_role': role(owner),
                        'earlier_overlapping_ranges': {run: sum(lo < at + width and at < hi for lo, hi in old)
                                                       for run, old in prior.items()},
                        'observed_row_and_storage_ms': {run: pair[i] for run, pair in HITS.items()}})
    return {'kind': 'za_stock_ordinary_dawn_shared_archive_owners', 'exact_visual_frames': {run: list(item[:2])
                for run, item in ENDPOINTS.items()}, 'coarse_capture_bracket_not_shared_clock': True,
            'matching_ranges': matched, 'pack_payloads_opened': 0, 'specific_native_dawn_dispatch_verified': False,
            'dusk_route_or_field_update_verified': False}


def self_test():
    prior = [(1, 100, 140, 1), (2, 300, 310, 2)]
    late = [(3, 100, 140, 4), (4, 110, 130, 4), (5, 200, 230, 6), (6, 500, 510, 7)]
    found, earlier = new_reads(prior + late, 3, 6)
    assert found == {(110, 20): (4, 4), (200, 30): (5, 6)} and len(earlier) == 2
    starts, names = (100, 140, 200), ('arc/demo.trtml.trpak', 'arc/seg.trscn.trpak')
    assert exact_owner(starts, names, 100, 40) == names[0]
    assert exact_owner(starts, names, 101, 39) is None and exact_owner(starts, names, 100, 36) is None
    print('Only exact first-seen ranges and whole named owner bounds qualify.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
