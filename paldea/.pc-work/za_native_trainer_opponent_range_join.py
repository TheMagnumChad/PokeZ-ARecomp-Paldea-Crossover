"""Attribute nine retained stock trainer-cohort ranges using only the archive directory."""

import json

from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_instance_owner_inventory import pinned
from za_native_station_asset_identity import pack_was_read
from za_native_station_third_consent_trace import archive_ranges, history
from za_native_station_threshold_trace import attribute
from za_native_trainer_timeline_members import PACKS, REPORT, REPORT_SHA, accept_attribution
from za_native_trace_packs import INPUT, PRIVATE, load_archive_index


HOLD = 'stock-royale-entry-01'
BATTLE = 'stock-royale-trainer-battle-01'
MOVE = 'stock-royale-trainer-move-01'
RUNS = (BATTLE, MOVE, HOLD)
HISTORIES = {
    BATTLE: ('d1ce4078ab654065a9fc2c2e8b8f21981d79e2316f045bfce518db43d8a01eef',
             '6758608ed485b6265dae2b24e8a30b3a3cfe30127d37b9875d1210e2bffb3118',
             '9a4ca11a5039f958dc0b8d393d1a26b17d528ea73aadcbb087c998402c6c7303', 2237, {}),
    MOVE: ('9cb80205ed239be3b6f5af14de83308ed3925cdaeb7bf044f5968f1f89a70ac6',
           'd08960dce630006d04fe335379c90393a8e17b57b756c31d21438385713fb502',
           '7360413c2036bf2516503deab0335a286133874ba7c1c87fef7af089cc8b70a5', 2254, {}),
    HOLD: ('9ef99bfaf7ba2a2143fd271dbd10ec05269ffc65ee089fa9c11e8383111dc818',
           '75ae37049a550d379debb8d97ad300af4b0df61f1463455ee2cca159152ce985',
           'b4242f1a1816d65b84de7898cca078edd8c9af46b6ca12004a720cbaa8ad4062', 2121, {}),
}
TIMELINE_SHA = '6cd2d76a8fc3cb27838636a946f5f22091f875f9852da66ac0cb1c875aaa9ab9'
CATALOGUE_SHA = '97e8b050a0f62486c77953811b73c755bc59f9888b6d0709562d35ee0b3e31c2'
ANCHORS = (((2189, 89_510), (2190, 89_510)), ((2186, 89_592), (2187, 89_593)))
EXPECTED_ROWS = ((2192, 2195), (2189, 2190, 2191, 2197, 2199, 2201, 2202))
UNSEEN_ROWS = ((2192,), (2191,))
NEXT_ROWS, MAX_MS = 24, 2000
PRESENTATION_FORMATS = ('.trtml.trpak', '.trlgt.trpak', '.trmdl.trpak', '.trmsh.trpak', '.trmbf.trpak',
                        '.trskl.trpak', '.trmdt.trpak', '.trmtr.trpak', '.bntx.trpak', '.tranm.trpak')


def anchors():
    accept_attribution(pinned(REPORT, REPORT_SHA))
    timeline = pinned(PRIVATE / 'runs/paldea-unified-za-stock-royale-trainer-timelines-01/child.log', TIMELINE_SHA)
    if (timeline['attribution_sha256'] != REPORT_SHA or timeline['trainer_challenge_visual_frame'] != 5320
            or timeline['battle_roster_transition_handler_verified'] is not False):
        raise ValueError('The exact historical trainer presentation receipt changed')
    evidence = [(path, owner, at, at + width) for path, (owner, _, at, width, _) in PACKS.items()]
    if [(row['path_candidate'], row['owner_pack']) for row in timeline['members']] != [row[:2] for row in evidence]:
        raise ValueError('The two exact timeline members changed')
    if not all(row['directory_owner_matches'] and row['complete_encoded_coverage']['baseline_reads']
               for row in timeline['members']):
        raise ValueError('Both timeline members need exact directory and encoded coverage receipts')
    return [(owner, start, end) for _, owner, start, end in evidence]


def cohorts(ranges, timelines):
    by_phase = []
    for trace, expected in zip(ranges[:2], ANCHORS, strict=True):
        matches = [tuple((i, ms) for i, lo, hi, ms in trace if (lo, hi) == (start, end))
                   for _, start, end in timelines]
        if matches != [(row,) for row in expected] or expected[1][0] != expected[0][0] + 1:
            raise ValueError('The exact adjacent full presentation interval pair changed in a positive control')
        pivot, first_ms = expected[1]
        admitted = {}
        for row in trace:
            ordinal, start, end, millis = row
            if pivot < ordinal <= pivot + NEXT_ROWS and 0 <= millis - first_ms <= MAX_MS:
                admitted.setdefault((start, end), row)
        by_phase.append(admitted)
    first, second = by_phase
    if (len(first), len(second), len(first.keys() & second.keys())) != (6, 11, 4):
        raise ValueError('The exact bounded positive comparison changed')
    complete = [{row[1:3] for row in trace} for trace in ranges]
    selected = [sorted(own[pair] for pair in own.keys() - other.keys()) for own, other in ((first, second), (second, first))]
    unseen = [tuple(row[0] for row in rows if row[1:3] not in complete[1 - i] | complete[2])
              for i, rows in enumerate(selected)]
    if tuple(tuple(row[0] for row in rows) for rows in selected) != EXPECTED_ROWS or tuple(unseen) != UNSEEN_ROWS:
        raise ValueError('Expected the same nine exact read differences and two unseen control comparisons')
    return selected, unseen


def identify(starts, names, ranges, selected, unseen, verified_paths):
    out = []
    for i, rows in enumerate(selected):
        for attributed, (_, start, end, _) in zip(attribute(starts, names, rows, ranges[2]), rows, strict=True):
            overlaps = attributed['named_overlaps']
            owner = None
            if (not attributed['interval_attribution_truncated'] and len(overlaps) == 1
                    and overlaps[0]['read_begins_at_pack_start'] and overlaps[0]['read_fully_within_pack']):
                pack = overlaps[0]['pack']
                index = names.index(pack)
                if (start, end) == (starts[index], starts[index + 1]):
                    owner = pack
            role = 'unclassified_exact_owner' if owner else 'no_unique_whole_named_owner'
            if owner in verified_paths:
                role = 'known_canonical_battle_or_trainer_data_without_typed_roster_proof'
            elif owner and owner.endswith(PRESENTATION_FORMATS):
                role = 'presentation_or_appearance_by_resource_format'
            ordinal = attributed['ordinal']
            out.append({'run': RUNS[i], 'raw_row': ordinal, 'requested_bytes': end - start,
                        'exact_range_absent_from_other_battle_and_hold': ordinal in unseen[i],
                        'range_overlaps_other_battle': pack_was_read((start, end - start), ranges[1 - i]),
                        'range_overlaps_no_challenge_hold': pack_was_read((start, end - start), ranges[2]),
                        'whole_named_owner': owner, 'known_canonical_path': verified_paths.get(owner), 'evidence': role})
    return out


def main():
    timelines = anchors()
    runs = [history(label, HISTORIES[label], authored_prefix='unified-za-') for label in RUNS]
    battle, move, hold = (row[0] for row in runs)
    if (any(control['supplied_save_seed'] != 'lumiose-open-01' for control in (battle, move, hold))
            or move['input'] != battle['input'] + ',5800:ZL:700,5900:Y:10'
            or battle['input'] != hold['input'].removesuffix(',4810:STICK_UP:42') + ',4780:STICK_65:360'):
        raise ValueError('The admitted stock shared approach or no-challenge control changed')
    ranges = [archive_ranges(row[1]) for row in runs]
    selected, unseen = cohorts(ranges, timelines)
    catalogue = pinned(PRIVATE / 'runs/paldea-unified-encounter-catalogue-01/child.log', CATALOGUE_SHA)['za']
    verified_paths = {row['catalogue_owner']: row['logical_path'] for row in catalogue['exact_canonical_owner_samples']}
    setup = receipt(INPUT / 'input-receipt.json')
    image = INPUT / 'za/romfs.bin'
    if image.resolve(strict=True) != image or not all(setup[key] is True for key in (
            'offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected the exact staged stock offline resource input')
    before = source_stamp(image)
    starts, names, extent, _ = load_archive_index(image)
    if (len(names) != catalogue['pack_names'] or len(names) != len(set(names))
            or any(end > extent for trace in ranges for _, _, end, _ in trace)
            or any(tuple(starts[names.index(owner):names.index(owner) + 2]) != (start, end)
                   for owner, start, end in timelines)):
        raise ValueError('The independently verified stock timeline directory anchors changed')
    result = identify(starts, names, ranges, selected, unseen, verified_paths)
    if source_stamp(image) != before or len(result) != 9:
        raise ValueError('The source or bounded attribution count changed')
    print(json.dumps({'scope_after_second_presentation_read': {'next_raw_rows': NEXT_ROWS, 'maximum_ms': MAX_MS},
                      'positive_scope_counts': [6, 11], 'shared_scope_range_count': 4,
                      'distinct_read_rows': result, 'pack_payloads_opened': 0,
                      'storage_clock_aligned_to_presented_frames': False,
                      'typed_roster_or_native_session_verified': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
