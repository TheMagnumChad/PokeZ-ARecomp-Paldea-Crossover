"""Attribute four retained Violet summary-read ranges without emitting owner names."""

from hashlib import sha256
from io import BytesIO
import json
import os

from probe_world_resources import _Budget, fnv
from violet_scene_dependencies import archive_members
from violet_scene_enrollment_attribution import IMAGE, PACK_ARCHIVE, PRIVATE, PROBE, STOCK_BUILD_ID, bounded, select_cuts
from violet_scene_stage import source_stamp
from za_native_station_profile_diff import WORK, load_control
from za_native_station_threshold_trace import attribute, difference
from za_native_trace_packs import load_archive_index, trace_rows


FRAME_CUTS = (5580, 6180, 6780)
CASES = {
    'lechonk': ('95a63987eebfa8f46a6c5fb88853e2e9aa26d4839f0f8affea21846adf1ca303',
                '62a3d89672a935309d70db6b36ba7760780b59fb786b8e2fcd7b0a35f29b72ff',
                '34758c2ba32c01d604a0223cf234d9a086eb292ffce12d0c556032f75679f221',
                '04702c077ac6d046e5629043b03ce4ea0db82058e91ca58ccc3c8918530fab5b', 1311,
                ((1290, 2_952_942_640, 3_696_240, 68_251), (1291, 2_440_689_680, 386_256, 68_284))),
    'sprigatito': ('b4eb963c90e66d0767f92c6379a3c45e373a8186138ecb407c225b1e7b1fe58d',
                   'c46bd797c0117cbbf982e85910f3e8fb8c1e423fbdcc6d46a979f09fbfbef581',
                   '53e919d3ea56d4c24fd393e5efa8416f129e6d5a3604180cdd7dc7d8c3b38b39',
                   '49651e4dfa476cc2d684cefa7fdddb00ce8129df7cc32676672f9546e2a415f7', 1336,
                   ((1309, 1_622_594_272, 1_031_568, 45_764), (1334, 7_717_159_104, 203_232, 109_976))),
}
MODELS = {name: f'pokemon/data/pm{dev}/pm{dev}_00_00/pm{dev}_00_00.trmdl'
          for name, dev in (('lechonk', '0915'), ('sprigatito', '0906'))}
ARCHIVE = PACK_ARCHIVE.encode('ascii')


def read_case(name):
    control_sha, receipt_sha, trace_sha, visual_sha, row_count, _ = CASES[name]
    label = f'retained-{name}-summary-01'
    run = PROBE / 'qa' / f'bedroom-route-{label}'
    job_label = f'paldea-violet-reference-{label}'
    control, digest = load_control(WORK / f'story-violet-reference-{label}.json')
    raw, _ = bounded(run / 'receipt.json', 64 * 1024)
    job = json.loads(bounded(PRIVATE / 'runs' / job_label / 'profile.json', 64 * 1024)[0])
    observed = json.loads(raw)
    trace, trace_stat = bounded(run / 'romfs-reads.log', 64 * 1024)
    if (digest != control_sha or sha256(raw).hexdigest() != receipt_sha or sha256(trace).hexdigest() != trace_sha
            or control['label'] != label or control['script'] != observed['scheduled_inputs']
            or (job['label'], job['status'], job['exit_code']) != (job_label, 'passed', 0)
            or not all(job[key] is True for key in ('all_children_exited', 'lease_released'))
            or observed['global_input_or_desktop_switch'] is not False or observed['launcher_build'] != STOCK_BUILD_ID
            or not all(observed[key] is True for key in ('passed', 'complete_capture_series', 'source_checkpoint_unchanged',
                'romfs_index_verified', 'romfs_mounted', 'script_unchanged'))
            or (observed['archive_trace']['successful_reads'], observed['archive_trace']['trace_sha256']) != (row_count, trace_sha)):
        raise ValueError('The retained summary provenance or control changed')
    stamps = {}
    for frame in FRAME_CUTS:
        file = f'f{frame:05}.png'
        png, stat = bounded(run / 'frames' / file, 8 * 1024**2)
        hashed = sha256(png).hexdigest()
        if hashed != observed['frame_sha256'][file] or (frame == FRAME_CUTS[-1] and hashed != visual_sha):
            raise ValueError('A reviewed summary or coarse time-cut capture changed')
        stamps[frame] = stat.st_mtime_ns
    trace_start = getattr(trace_stat, 'st_birthtime_ns', None)
    if trace_start is None and os.name == 'nt':
        trace_start = trace_stat.st_ctime_ns
    cuts = select_cuts(list(FRAME_CUTS), stamps, trace_start, None, FRAME_CUTS[0])
    rows = list(trace_rows(BytesIO(trace)))
    if len(rows) != row_count or any(path != ARCHIVE or not width for path, _, width, _ in rows):
        raise ValueError('Expected the trace rows for only the original archive')
    return control, observed, rows, cuts


def exclusive(name, new, other):
    ranges, rest = difference(new, other)
    signature = tuple((ordinal, start, stop - start, ms) for ordinal, start, stop, ms in ranges)
    if signature != CASES[name][-1] or rest:
        raise ValueError('Expected only the two fixed exact ranges for this summary replay')
    return ranges


def kind(pack):
    stem = pack.removesuffix('.trpak').casefold()
    if stem.endswith(('.trscn', '.trwld', '.imap', '.trins', '.trsot')):
        return 'scene_or_world_placement'
    if stem.startswith(('arc/uidata', 'arc/ui_')):
        return 'interface_resource'
    if stem.endswith(('.trmdl', '.trmsh', '.trmbf', '.trmtr')):
        return 'render_descriptor_or_buffer'
    if stem.endswith(('.trmdt', '.tranm', '.trskl', '.traef')):
        return 'motion_skeleton_or_effect_resource'
    if stem.endswith(('.bntx', '.trtex', '.trtbf')):
        return 'texture_resource'
    return 'other_named_resource'


def timing(millis, cuts):
    if millis < cuts[0]:
        return 'before_common_party_menu_capture'
    if millis < cuts[1]:
        return 'between_party_menu_and_first_confirm_captures'
    if millis < cuts[2]:
        return 'between_first_confirm_and_reviewed_summary_captures'
    return 'at_or_after_reviewed_summary_capture'


def redact(row, widths, cuts, model_owners):
    matches = row['named_overlaps']
    result = {'ordinal': row['ordinal'], 'storage_ms': row['first_read_ms'], 'request_bytes': row['bytes_requested'],
              'coarse_timing': timing(row['first_read_ms'], cuts), 'named_overlaps': len(matches),
              'owner_attribution_truncated': row['interval_attribution_truncated']}
    if len(matches) == 1 and not row['interval_attribution_truncated'] and matches[0]['read_fully_within_pack']:
        match, = matches
        owner = match['pack']
        whole = match['read_begins_at_pack_start'] and widths[owner] == row['bytes_requested']
        result.update(owner_suffix_role=kind(owner), whole_named_owner_requested=whole,
                      owner_overlap_in_other_replay=match['pack_interval_also_read_in_no_prompt'],
                      exact_model_member_owner_matches=sorted(name for name, owners in model_owners.items()
                                                              if whole and owners == [owner]))
    return result


def main():
    runs = {name: read_case(name) for name in CASES}
    left, lech, _, _ = runs['lechonk']
    right, sprig, _, _ = runs['sprigatito']
    common = ('baseline', 'baseline_frame', 'capture')
    if (any(left[key] != right[key] for key in common) or left['script'] != right['script'][:-2] + ['5730 DOWN 10'] + right['script'][-2:]
            or lech['retained_seed_sha256'] != sprig['retained_seed_sha256']
            or lech['archive_trace']['probe_sha256'] != sprig['archive_trace']['probe_sha256']):
        raise ValueError('Expected the same exact seed and script with one extra party selection input')
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    if any(report['bound_sha256']['source_romfs_index'] != sha256(index).hexdigest() for report in (lech, sprig)):
        raise ValueError('Both replays must bind the same original source archive index')
    trace_diffs = {name: exclusive(name, run[2], runs[other][2]) for name, run, other in
                   (('lechonk', runs['lechonk'], 'sprigatito'), ('sprigatito', runs['sprigatito'], 'lechonk'))}
    stamp = source_stamp(IMAGE)
    starts, names, size, _ = load_archive_index(IMAGE)
    widths = {name: starts[i + 1] - starts[i] for i, name in enumerate(names) if name}
    keys = {name: fnv(path) for name, path in MODELS.items()}
    directory = archive_members(IMAGE, stamp[0], keys.values(), _Budget())
    model_owners = {name: directory[key] for name, key in keys.items()}
    reports = {}
    for name, other in (('lechonk', 'sprigatito'), ('sprigatito', 'lechonk')):
        held = [(i, at, at + width, ms) for i, (_, at, width, ms) in enumerate(runs[other][2], 1)]
        if any(end > size for _, _, end, _ in held + trace_diffs[name]):
            raise ValueError('A recorded archive-relative range exceeds the exact archive')
        rows = attribute(starts, names, trace_diffs[name], held)
        reports[name] = [redact(row, widths, runs[name][3], model_owners) for row in rows]
    if stamp != source_stamp(IMAGE):
        raise ValueError('The original source archive changed during directory attribution')
    print(json.dumps({'reviewed_summary_frame': FRAME_CUTS[-1], 'range_attributions_by_selection': reports,
                      'exact_root_path_probe_owner_counts': {name: len(owners) for name, owners in model_owners.items()},
                      'frame_storage_alignment_verified': False, 'selection_caused_archive_read_verified': False,
                      'pack_payloads_read': 0}, indent=2), flush=True)


if __name__ == '__main__':
    main()
