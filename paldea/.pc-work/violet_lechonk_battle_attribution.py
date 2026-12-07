"""Attribute the bounded archive read window around the reviewed wild battle entry."""

from hashlib import sha256
from io import BytesIO
import json
import os
import re

from probe_world_resources import _Budget, fnv
from violet_retained_field_owners import IMAGE, PROBE, READ_COUNT, RUN, SPAWN, TRACE_CAP, TRACE_SHA, bounded, fingerprints
from violet_scene_dependencies import archive_members
from violet_scene_enrollment_attribution import PRIVATE, select_cuts
from violet_scene_stage import source_stamp
from violet_summary_range_join import ARCHIVE, MODELS, exclusive, kind, read_case
from za_native_station_profile_diff import WORK, load_control
from za_native_station_threshold_trace import attribute, difference
from za_native_trace_packs import load_archive_index, trace_rows


LABEL = 'retained-poco-trail-01'
DEST = PROBE / 'qa' / f'bedroom-route-{LABEL}'
CONTROL_SHA = '7f180a14a9c5d3b3c12dd98a3bf1f1be94359812c40c184eaf692d9592a44a3c'
RECEIPT_SHA = 'bcf7249e1b6d02fef56c3a6aa3094747c3d98916c98d642f9fc0d3c714030bfd'
BATTLE_TRACE_SHA = 'f96294f77476219340d118ee374bfc137dd01365511d7fd9a036552e2d8352cb'
SUMMARY_REPORT = PRIVATE / 'runs/paldea-violet-summary-range-join-01/child.log'
SUMMARY_SHA = 'e7a86c4943f9f101260cc6cf93f8815dcbf159f1a235aebeb11a495aa0bb83e0'
FRAMES = {3780: '4fa2bf8974bd57f302afe9bd275001ea16daae1b874801ae0517a575573c0734',
          4080: '2e0340905c307644cd48b9b34ab5c52e190d2ff1ed6dbd8f278f0dd25dba0174',
          4680: 'f055de7d54f888c67f5de63fa4138a68906041154d570f5fb001c54b213f3425'}
FAMILY = re.compile(r'arc/pokemondatapm(?P<id>[0-9]{4})(?P<form>pm(?P=id)_[0-9]{2}_[0-9]{2})')
MOVE = ['3900 LSTICK 12000 27000 145', '4400 LSTICK 0 28000 220']
SPECIES_PAIRS = (('lechonk', 'sprigatito'), ('sprigatito', 'lechonk'))


def trace_history(run, expected_sha, count):
    raw, stat = bounded(run / 'romfs-reads.log', TRACE_CAP)
    rows = list(trace_rows(BytesIO(raw)))
    if (sha256(raw).hexdigest() != expected_sha or len(rows) != count
            or any(path != ARCHIVE or not width for path, _, width, _ in rows)):
        raise ValueError('Expected the intact original archive-only trace')
    return rows, stat


def battle_history(hold_receipt):
    control, actual_sha = load_control(WORK / f'story-violet-reference-{LABEL}.json')
    raw, _ = bounded(DEST / 'receipt.json', 64 * 1024)
    receipt = json.loads(raw)
    job_id = f'paldea-violet-reference-{LABEL}'
    job = json.loads(bounded(PRIVATE / 'runs' / job_id / 'profile.json', 64 * 1024)[0])
    if (actual_sha != CONTROL_SHA or sha256(raw).hexdigest() != RECEIPT_SHA
            or control['baseline'] != RUN.name or control['baseline_frame'] != 3780
            or control['script'] != hold_receipt['scheduled_inputs'] + MOVE
            or control['script'] != receipt['scheduled_inputs']
            or (job['label'], job['status'], job['exit_code']) != (job_id, 'passed', 0)
            or not all(job[k] is True for k in ('all_children_exited', 'lease_released'))
            or not all(receipt[k] is True for k in ('passed', 'complete_capture_series', 'romfs_mounted',
                'source_checkpoint_unchanged', 'script_unchanged', 'romfs_index_verified'))
            or receipt['global_input_or_desktop_switch'] is not False
            or any(receipt[k] != hold_receipt[k] for k in ('launcher_build', 'retained_seed_sha256'))
            or receipt['archive_trace']['probe_sha256'] != hold_receipt['archive_trace']['probe_sha256']):
        raise ValueError('Expected the matched original seed and the exact reviewed wild battle route')
    trace, stat = trace_history(DEST, BATTLE_TRACE_SHA, 1300)
    stamps = {}
    for frame, digest in FRAMES.items():
        name = f'f{frame:05}.png'
        png, metadata = bounded(DEST / 'frames' / name, 8 * 1024**2)
        if sha256(png).hexdigest() != digest or receipt['frame_sha256'][name] != digest:
            raise ValueError('A reviewed battle frame changed')
        stamps[frame] = metadata.st_mtime_ns
    trace_start = getattr(stat, 'st_birthtime_ns', None)
    if trace_start is None and os.name == 'nt':
        trace_start = stat.st_ctime_ns
    return receipt, trace, select_cuts(list(FRAMES), stamps, trace_start, None, 3780)


def window(battle, hold, cuts):
    new, _ = difference(battle, hold)
    reverse, _ = difference(hold, battle)
    tail = [(i, start, start + width, ms) for i, (_, start, width, ms) in enumerate(battle, 1) if cuts[0] < ms <= cuts[-1]]
    if (len(new) != 24 or reverse or len(tail) != 26 or set(new) - set(tail)
            or sum(ms <= cuts[1] for _, _, _, ms in new) != 23):
        raise ValueError('Expected the exact 24 exclusive and two repeated start-of-battle reads')
    return tail, {row[0] for row in new}


def whole_owner(row, widths):
    matches = row['named_overlaps']
    if len(matches) != 1 or row['interval_attribution_truncated']:
        return None
    match, = matches
    name = match['pack']
    return name if (match['read_begins_at_pack_start'] and match['read_fully_within_pack']
                    and widths[name] == row['bytes_requested']) else None


def model_queries(owners):
    queries = {path: species for species, path in MODELS.items()}
    observed = {}
    for pack in set(owners):
        match = FAMILY.match(pack)
        if match:
            code, form = match['id'], match['form']
            observed[f'pokemon/data/pm{code}/{form}/{form}.trmdl'] = form
    if len(observed) <= 6:
        for path, form in observed.items():
            queries.setdefault(path, form)
    return queries, len(observed) > 6


def summary_history(summaries):
    raw, _ = bounded(SUMMARY_REPORT, 16 * 1024)
    proof = json.loads(raw)
    if (sha256(raw).hexdigest() != SUMMARY_SHA or proof['reviewed_summary_frame'] != 6780 or proof['pack_payloads_read'] != 0
            or proof['exact_root_path_probe_owner_counts'] != dict.fromkeys(MODELS, 0)):
        raise ValueError('Expected the exact earlier redacted summary owner report')
    observations = {}
    for name, other in SPECIES_PAIRS:
        ranges = exclusive(name, summaries[name][2], summaries[other][2])
        rows = proof['range_attributions_by_selection'][name]
        observations[name] = {}
        for (ordinal, start, stop, ms), row in zip(ranges, rows, strict=True):
            if ((row['ordinal'], row['request_bytes'], row['storage_ms']) != (ordinal, stop - start, ms)
                    or not row['whole_named_owner_requested'] or row['exact_model_member_owner_matches']):
                raise ValueError('The retained summary range classification changed')
            observations[name][start, stop - start] = row['owner_suffix_role']
    return observations


def main():
    hold_receipt = fingerprints()
    receipt, battle, cuts = battle_history(hold_receipt)
    hold, _ = trace_history(RUN, TRACE_SHA, READ_COUNT)
    summaries = {name: read_case(name) for name in MODELS}
    summary_exclusive = summary_history(summaries)
    summary_keys = {name: {row[1:3] for row in case[2]} for name, case in summaries.items()}
    raw, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    digest = sha256(raw).hexdigest()
    if any(report['bound_sha256']['source_romfs_index'] != digest for report in (receipt, hold_receipt, *(v[1] for v in summaries.values()))):
        raise ValueError('Expected the same original Violet archive metadata for all retained receipts')
    tail, new = window(battle, hold, cuts)
    stamp = source_stamp(IMAGE)
    starts, names, archive_width, _ = load_archive_index(IMAGE)
    widths = {name: starts[i + 1] - starts[i] for i, name in enumerate(names) if name}
    ranges = {name: (starts[i], widths[name]) for i, name in enumerate(names) if name}
    held = [(i, at, at + width, ms) for i, (_, at, width, ms) in enumerate(hold, 1)]
    if any(end > archive_width for _, _, end, _ in tail + held):
        raise ValueError('A retained archive range exceeds the exact source')
    rows = attribute(starts, names, tail, held)
    selected = [(row, whole_owner(row, widths)) for row in rows]
    queries, exceeded = model_queries(owner for _, owner in selected if owner)
    keys = {path: fnv(path) for path in queries}
    if len(set(keys.values())) != len(keys):
        raise ValueError('Bounded model reference keys collided')
    directory = archive_members(IMAGE, stamp[0], keys.values(), _Budget())
    if any(directory[keys[path]] for path in MODELS.values()):
        raise ValueError('The earlier exact summary model key absence changed')
    model_owners = {queries[path]: owners[0] for path, key in keys.items() if len(owners := directory[key]) == 1 and owners[0] in ranges}
    hold_keys = {(start, stop - start) for _, start, stop, _ in held}
    early_battle = {row[1:3] for row in battle if row[3] < cuts[0]}
    shared_early = {label: ranges[pack] in hold_keys & early_battle for label, pack in model_owners.items()}
    out = []
    for row, owner in selected:
        read_key = row['offset'], row['bytes_requested']
        where = 'before_transition_capture' if row['first_read_ms'] <= cuts[1] else 'between_transition_and_stable_fight_captures'
        out.append({'ordinal': row['ordinal'], 'storage_ms': row['first_read_ms'], 'request_bytes': read_key[1],
                    'coarse_phase': where, 'exact_range_absent_from_hold': row['ordinal'] in new,
                    'entire_named_owner_read': owner is not None, 'owner_class': kind(owner) if owner else None,
                    'known_spawn_data_owner_by_name': owner in SPAWN,
                    'exact_model_path_owner_labels': sorted(label for label, pack in model_owners.items() if pack == owner),
                    'also_in_summaries': sorted(name for name, history in summary_keys.items() if read_key in history),
                    'exclusive_summary_roles_for_same_range': {name: history[read_key] for name, history in summary_exclusive.items()
                                                               if read_key in history}})
    if source_stamp(IMAGE) != stamp:
        raise ValueError('The original source changed during directory attribution')
    print(json.dumps({'visually_reviewed_frames': list(FRAMES), 'prior_outdoor_visible_wild_frame': 3780,
                      'battle_window': out, 'exact_candidate_model_owner_already_read_in_both_before_contact': shared_early,
                      'prior_summary_exact_base_model_owner_counts': dict.fromkeys(MODELS, 0),
                      'lechonk_summary_exclusive_ranges_present_in_battle': sum((at, width) in summary_exclusive['lechonk']
                                                                               for _, at, width, _ in battle),
                      'additional_model_family_queries_withheld_by_bound': exceeded, 'pack_payloads_read': 0,
                      'storage_and_present_time_exactly_aligned': False,
                      'live_model_or_species_registration_verified_by_archive_observation': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
