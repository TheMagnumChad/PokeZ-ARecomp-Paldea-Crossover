"""Check the one declared stock outdoor event-battle scene against the retained Royale pair."""

from argparse import ArgumentParser
from time import monotonic
import json

from za_native_hotel_saved_pose_compare import released_report
from za_native_royale_state_writers import RECEIPTS, released_receipt, transition
from za_native_station_asset_identity import member_coverage
from za_native_station_third_consent_trace import archive_ranges
from za_native_trainer_challenge_trace import CHALLENGE, HOLD, historical_trace
from za_poco_t1_activation_scene import Archive, IMAGE, LEAF_LIMIT, PACK_LIMIT, _Budget, fnv, read_member, scene_projection, source_stamp
from za_poco_t1_field_activation_edges import PARENT_JOB, PARENT_SHA, exact_edges, index_paths


LINK = '../t1/sub_scene/t1_event_battle_area_/t1_event_battle_area.trscn'


def read_scope(candidates, directory):
    entries = [(path, owner) for path in candidates for owner in directory[fnv(path)]]
    if len(entries) > 1:
        raise ValueError('Expected a unique stock event battle scene member across the two exact aliases')
    return entries[0] if entries else None


def coverage_class(hold, approach):
    return {(False, False): 'neither_complete', (False, True): 'approach_only_complete',
            (True, False): 'hold_only_complete', (True, True): 'both_complete'}[bool(hold), bool(approach)]


def probe():
    event = {role: released_receipt(f'stock-royale-event-{role}-01', digest)['royale_event_state']
             for role, digest in RECEIPTS.items()}
    transition(**event)
    controls, reads = {}, {}
    for run in (HOLD, CHALLENGE):
        controls[run], rows = historical_trace(run)
        reads[run] = archive_ranges(rows)
    if (controls[HOLD]['supplied_save_seed'] != controls[CHALLENGE]['supplied_save_seed']
            or controls[HOLD]['input'].split(',')[:-1] != controls[CHALLENGE]['input'].split(',')[:-1]):
        raise ValueError('Expected the common stock gate-entry prefix and distinct final routes')

    candidates = exact_edges(released_report(PARENT_JOB, PARENT_SHA), (LINK,))[LINK]
    budget, stamp = _Budget(), source_stamp(IMAGE)
    budget.deadline = monotonic() + 1.45
    directory, _ = index_paths(candidates, stamp, budget)
    selected = read_scope(candidates, directory)
    result = {'kind': 'za_stock_royale_declared_event_battle_area', 'declared_subscene': LINK,
              'stock_parent_receipt_sha256': PARENT_SHA, 'paired_event_state_receipt_sha256': RECEIPTS,
              'state_sample_bracket': [5250, 5280], 'matched_read_runs': [HOLD, CHALLENGE],
              'trace_clock_aligned_to_state_samples': False, 'scene_members_decoded': 0,
              'battle_admission_consumer_verified': False, 'trainer_team_or_placement_verified': False}
    if selected is None:
        result['status'] = 'two_exact_aliases_missing'
    else:
        path, owner = selected
        result.update(logical_path=path, owner=owner)
        with IMAGE.open('rb') as stream:
            archive = Archive(IMAGE, stream, budget)
            start, width = archive.packs[fnv(owner)]
            if not 0 < width <= PACK_LIMIT:
                result['status'] = 'one_owner_exceeds_bound'
            elif not any(lo < start + width and start < hi for rows in reads.values() for _, lo, hi, _ in rows):
                result['status'] = 'one_owner_has_no_overlap_in_matched_traces'
            else:
                if fnv(path) not in archive.read_pack(owner, maximum_width=PACK_LIMIT)[2]:
                    raise ValueError('The exact indexed battle scene must be present in its named owner')
                hold, approach = (member_coverage(archive, owner, path, reads[run]) for run in (HOLD, CHALLENGE))
                result['status'] = coverage_class(hold, approach)
                result['complete_encoded_member_coverage'] = {HOLD: hold, CHALLENGE: approach}
                if approach:
                    entry, data, refusal = read_member(archive, owner, fnv(path), LEAF_LIMIT)
                    if refusal:
                        result['scene_projection'] = {'status': refusal}
                    else:
                        topology = scene_projection(data, budget)
                        result.update(scene_members_decoded=1, decoded_bytes=len(data),
                                      decoded_sha256=entry['decoded_sha256'],
                                      scene_projection={key: topology[key] for key in ('status', 'direct_root_count',
                                          'root_subscene_link_count', 'direct_types', 'first_child_types') if key in topology})
                if len(archive.opened) != 1 or archive.total_read != width:
                    raise ValueError('The exact single-owner event battle scope changed')
    budget.check()
    if source_stamp(IMAGE) != stamp:
        raise ValueError('The staged original archive changed during the event battle scene check')
    return result


def self_test():
    paths = ('fixture.trscn', 'fixture_0.trscn')
    first, second = map(fnv, paths)
    assert read_scope(paths, {first: [], second: []}) is None
    assert read_scope(paths, {first: [], second: ['fixture.trpak']}) == (paths[1], 'fixture.trpak')
    try:
        read_scope(paths, {first: ['fixture.trpak'], second: ['fixture.trpak']})
    except ValueError:
        pass
    else:
        raise AssertionError('Two aliases are ambiguous even when they share a pack')
    assert coverage_class(None, True) == 'approach_only_complete'
    assert coverage_class(True, True) == 'both_complete'
    assert coverage_class(True, None) == 'hold_only_complete'
    assert coverage_class(None, None) == 'neither_complete'
    print('Exact alias uniqueness and paired read coverage checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
