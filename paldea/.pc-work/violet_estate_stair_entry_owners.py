"""Attribute only complete scene, event and camera reads around Violet's stair entry."""

from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os

from violet_after_mother_owner_attribution import archive_owner_rows
from violet_opening_yard_owners import NAME, between, checked_replay, overlap_count
from violet_poco_path_owner_delta import frame_stamp
from violet_scene_enrollment_attribution import IMAGE, PRIVATE, PROBE, bounded, capture_name, json_input, require, select_cuts
from violet_scene_stage import source_stamp
from za_native_scene_delivery import contiguous_coverage
from za_native_trace_packs import load_archive_index


HOLD, ENTRY = 'bedroom-route-estate-stairs-01', 'bedroom-route-estate-stair-entry-01'
CHECKPOINT = 'bedroom-route-rotom-estate-road-save-01'
PINS = {
    HOLD: ('19b07c0861dc138ca69c9878247261cdc02bbfc5bb39f9dcdb8f043443b2fea5',
           '4c4a1b444ddb0e1fa2ba924efe500cdcdad38e0a2797055a49d85dba3bf2f647', 1316, CHECKPOINT),
    ENTRY: ('30456fe28f433eb85c6e63825f20684972a5bf5e6a0ec04b4efa71bd650d259e',
            '777f9cc06f225d84e9096a1629097333079a5276204eff611722602cb1357b05', 1352, CHECKPOINT),
}
HOLD_FRAME = (11480, '4e854d38d7eef245755de3ca7531f4c92b043a98e5d46523cba5f918cb0fc842')
ENTRY_FRAMES = {
    12080: '05e97d3553f585655dde4babecea596a5b2ace71e22a313cf246274e351c4f39',
    12680: '61ab2f653a73d0aa1634b405c4fa57906cdff49670e1c051121ff33aa59be97f',
    13280: '3713180ef2c33c84a740f5797ad47999d5eea6234ffd1aa4fb34c706c38c792a',
}
ENTRY_SUFFIX = ['11680 RSTICK 24000 0 8', '12180 LSTICK 0 28000 440']
DELIVERY_SUFFIX = [{'input': 'RSTICK 24000 0', 'tick': 11680, 'present': 11680},
                   {'input': 'LSTICK 0 28000', 'tick': 12180, 'present': 12180}]
ROLES = {'trscn': 'scene', 'trtml': 'event_timeline', 'trcma': 'camera'}
TRACE_OWNER_LIMIT = 48
PRIOR_JOB = 'paldea-violet-estate-stair-entry-owners-01'
PRIOR_SHA = '1555ef24f0028284b1bc24fc8294f8f2022a0c424f36ce7ac69e2e2c702f11a6'


def controls():
    hold_path, entry_path = (PROBE / 'qa' / name for name in (HOLD, ENTRY))
    retained = json_input(hold_path / 'receipt.json')
    hold, old, _ = checked_replay(HOLD, PINS[HOLD], retained)
    entry, rows, trace_stat = checked_replay(ENTRY, PINS[ENTRY], retained)
    baseline = {'run': HOLD, 'receipt_sha256': PINS[HOLD][0], 'frame': HOLD_FRAME[0],
                'frame_sha256': HOLD_FRAME[1], 'checkpoint': CHECKPOINT}
    require(entry['baseline'] == baseline and hold['bound_sha256'] == entry['bound_sha256']
            and hold['archive_trace']['probe_sha256'] == entry['archive_trace']['probe_sha256']
            and len(hold['scheduled_inputs']) == len(hold['observed_inputs']) == 10
            and entry['scheduled_inputs'] == hold['scheduled_inputs'] + ENTRY_SUFFIX
            and entry['observed_inputs'] == hold['observed_inputs'] + DELIVERY_SUFFIX,
            'estate_stair_native_saved_road_checkpoint_or_movement_prefix_changed')
    frame_stamp(hold_path, hold, (capture_name(HOLD_FRAME[0]), HOLD_FRAME[1]))
    stamps = {n: frame_stamp(entry_path, entry, (capture_name(n), digest)) for n, digest in ENTRY_FRAMES.items()}
    birth = getattr(trace_stat, 'st_birthtime_ns', trace_stat.st_ctime_ns if os.name == 'nt' else None)
    frames = list(ENTRY_FRAMES)
    cuts = select_cuts(frames, stamps, birth, None, frames[0])
    return old, rows, cuts, entry['bound_sha256']['source_romfs_index']


def role(name):
    matched = NAME.fullmatch(name) if name else None
    if not matched:
        return None
    suffix = matched['suffix']
    if suffix in ROLES:
        return ROLES[suffix]
    if suffix in ('trins', 'trsot', 'blua') and any(word in name.casefold() for word in ('event', 'scenario')):
        return 'event_named_owner'
    return None


def bounded_delta(hold, entry, cuts):
    start, _, stop = cuts
    before = hold + [row for row in entry if row[3] <= start]
    window = between(entry, (start, stop))
    require(0 < len(window) <= TRACE_OWNER_LIMIT, 'estate_stair_reviewed_coarse_entry_request_bound_changed')
    return [row for row in window if not overlap_count(before, row[1], row[1] + row[2])]


def named_delta(starts, names, width, delta, black):
    matches = {}
    for row in archive_owner_rows(starts, names, width, delta):
        name = row['contained_owner']
        if row['exact_whole_named_owner_read'] and (classified := role(name)):
            row.update(candidate_role_from_owner_name=classified, before_or_at_coarse_fade=row['observer_millis'] <= black)
            matches.setdefault(name, row)
    return list(matches.values())


def coverage_counts(starts, names, width, delta):
    counts = dict.fromkeys(('complete_named', 'contained_partial_named', 'crossing', 'contained_unnamed', 'outside_indexed_packs'), 0)
    other_complete, other_partial = Counter(), Counter()
    partial_target = defaultdict(list)
    target_widths = {}
    for row in archive_owner_rows(starts, names, width, delta):
        start, size = row['read_start'], row['read_width']
        i = bisect_right(starts, start) - 1
        if start + size <= starts[0] or start >= starts[-1]:
            counts['outside_indexed_packs'] += 1
        elif i < 0 or start + size > starts[i + 1]:
            counts['crossing'] += 1
        elif not (name := row['contained_owner']):
            counts['contained_unnamed'] += 1
        else:
            whole = row['exact_whole_named_owner_read']
            counts['complete_named' if whole else 'contained_partial_named'] += 1
            if role(name):
                if not whole:
                    partial_target[name].append((start - starts[i], start + size - starts[i]))
                    target_widths[name] = starts[i + 1] - starts[i]
            else:
                detector = NAME.fullmatch(name)
                suffix = detector['suffix'] if detector else 'unclassified_name_format'
                (other_complete if whole else other_partial)[suffix] += 1
    require(sum(counts.values()) == len(delta), 'estate_stair_archive_category_counts_do_not_cover_exact_delta')
    return {'requests_by_coverage': counts, 'other_complete_named_extensions': dict(sorted(other_complete.items())),
            'other_contained_partial_named_extensions': dict(sorted(other_partial.items())),
            'event_scene_camera_owners_with_contained_partial_reads': len(partial_target),
            'event_scene_camera_owners_covered_by_combined_partial_reads': sum(
                contiguous_coverage(spans) == target_widths[name] for name, spans in partial_target.items())}


def prior_result():
    root = PRIVATE / 'runs' / PRIOR_JOB
    raw, _ = bounded(root / 'child.log', 32 * 1024)
    job = json_input(root / 'profile.json')
    report = json.loads(raw)
    require(sha256(raw).hexdigest() == PRIOR_SHA and (job['label'], job['status'], job['exit_code']) == (PRIOR_JOB, 'passed', 0)
            and job['lease_released'] is True and job['all_children_exited'] is True
            and report['entry_only_nonoverlapping_requests'] == 25 and report['whole_entry_only_event_scene_camera_owners'] == [],
            'estate_stair_expected_prior_exact_empty_named_candidate_result')
    return report


def story_archives(starts, names, width, delta):
    result = {}
    for row in archive_owner_rows(starts, names, width, delta):
        name = row['contained_owner']
        matched = NAME.fullmatch(name) if name else None
        if row['exact_whole_named_owner_read'] and matched and matched['suffix'] in ('arc', 'tbl'):
            suffix = matched['suffix']
            require(suffix not in result, 'estate_stair_expected_one_archive_for_each_exact_suffix')
            result[suffix] = row
    require(result.keys() == {'arc', 'tbl'}, 'estate_stair_exact_story_archive_candidates_missing')
    return result


def main(*, coverage=False, story_candidates=False):
    prior = prior_result() if coverage or story_candidates else None
    old, rows, cuts, index_hash = controls()
    delta = bounded_delta(old, rows, cuts)
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(sha256(index).hexdigest() == index_hash, 'estate_stair_original_violet_index_changed')
    before = source_stamp(IMAGE)
    starts, names, width, _ = load_archive_index(IMAGE)
    found = named_delta(starts, names, width, delta, cuts[1])
    require(source_stamp(IMAGE) == before, 'estate_stair_original_source_changed')
    report = {'kind': 'violet_original_estate_stair_entry_owner_attribution', 'shared_checkpoint': CHECKPOINT,
              'archive_trace_sha256_by_run': {name: pin[1] for name, pin in PINS.items()},
              'reviewed_capture_frames': list(ENTRY_FRAMES), 'coarse_png_write_cuts_observer_ms': cuts,
              'coarse_capture_timing_error_bounded': False, 'entry_only_nonoverlapping_requests': len(delta),
              'whole_entry_only_event_scene_camera_owners': found,
              'native_event_callback_or_story_flag_verified': False, 'pack_payloads_opened': 0}
    if prior is not None:
        require(report == prior, 'estate_stair_coverage_inputs_differ_from_the_prior_exact_attribution')
    if coverage:
        report = {'kind': 'violet_estate_stair_entry_exact_request_coverage', 'prior_report_sha256': PRIOR_SHA,
                  'entry_only_nonoverlapping_requests': len(delta), 'coarse_png_write_cuts_observer_ms': cuts,
                  **coverage_counts(starts, names, width, delta), 'preload_or_native_event_callback_verified': False,
                  'pack_payloads_opened': 0}
    elif story_candidates:
        require(len(delta) == 25, 'estate_stair_exact_story_archive_candidate_scope_changed')
        report = {'kind': 'violet_estate_stair_entry_two_named_archives', 'prior_report_sha256': PRIOR_SHA,
                  'entry_only_nonoverlapping_requests': len(delta),
                  'whole_named_story_data_candidates': story_archives(starts, names, width, delta),
                  'native_event_callback_verified': False, 'pack_payloads_opened': 0}
    print(json.dumps(report, separators=(',', ':'), allow_nan=False), flush=True)


def self_test():
    prior = prior_result()
    held, entry, cuts, _ = controls()
    assert len(held) == 1316 and len(entry) == 1352 and len(bounded_delta(held, entry, cuts)) == prior['entry_only_nonoverlapping_requests']
    toy = [(2, 200, 10, 9), (3, 100, 100, 12), (4, 200, 100, 12),
           (5, 300, 100, 13), (6, 400, 99, 14), (7, 500, 100, 15), (8, 600, 100, 30)]
    result = bounded_delta([(1, 190, 10, 1)], toy, (10, 14, 20))
    names = ('arc/held.trscn.trpak', 'arc/precut.trscn.trpak', 'arc/scene.trtml.trpak',
             'arc/partial.trcma.trpak', 'arc/model.trmdl.trpak', 'arc/outside.trscn.trpak')
    rows = named_delta((100, 200, 300, 400, 500, 600, 700), names, 700, result, 14)
    assert len(rows) == 1 and rows[0]['contained_owner'] == names[2] and rows[0]['before_or_at_coarse_fade']
    spans = ((1, 100, 40, 1), (2, 140, 60, 2), (3, 200, 100, 3), (4, 330, 20, 4),
             (5, 390, 20, 5), (6, 80, 10, 6), (7, 420, 10, 7))
    check = coverage_counts((100, 200, 300, 400, 500), (names[2], names[4], None, names[4]), 500, spans)
    assert check['requests_by_coverage'] == dict(complete_named=1, contained_partial_named=3, crossing=1,
                                                 contained_unnamed=1, outside_indexed_packs=1)
    assert check['other_complete_named_extensions'] == check['other_contained_partial_named_extensions'] == {'trmdl': 1}
    assert check['event_scene_camera_owners_covered_by_combined_partial_reads'] == 1
    assert set(story_archives((100, 200, 300), ('arc/topic.arc.trpak', 'arc/messages.tbl.trpak'), 300,
                              ((1, 100, 100, 1), (2, 200, 100, 2)))) == {'arc', 'tbl'}
    print('Sealed exact delta, whole and partial coverage, crossing, unnamed and outside-index checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--coverage', action='store_true')
    mode.add_argument('--story-candidates', action='store_true')
    args = parser.parse_args()
    self_test() if args.self_test else main(coverage=args.coverage, story_candidates=args.story_candidates)
