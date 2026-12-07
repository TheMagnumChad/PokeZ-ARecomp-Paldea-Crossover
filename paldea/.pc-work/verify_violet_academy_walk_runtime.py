"""Compare exact private Academy crossing overlays and their native read coverage."""

from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from violet_scene_academy_walk_seam import ALIASES
from violet_scene_academy_wall_stage import DOOR_PATH, PARENT, checked_json
from violet_scene_enrollment_attribution import bounded
from violet_scene_station_assets import ACADEMY_WALK_PAIR, ACADEMY_WALK_SUPPORT
from za_native_hotel_npc_empty import NAME as EMPTY, PATH as SPAWNER
from za_native_scene_delivery import QA, contiguous_coverage, ingredient, recent_digest_coverage
from za_native_trace_packs import PRIVATE, TRACE_LIMIT, trace_path, trace_rows


WALK_SHA = '9e39c0f701f4940b3712c0f2ba6819e84ce224a929b8fa2ffc7f081c1ffe2670'
EMPTY_SHA = '9d6bc938b452e12043252a5edae82fc2d4c143f4fe81fed2d0bac10078464dfd'
SPAWNER_SHA = 'b68216ee5de1893cfbf28594e304c7bed9e474ab2642acc5893161c0c44505ef'
RUNS = {'support': ('hotel-acad-walk-s1-01', ACADEMY_WALK_SUPPORT), 'pair': ('hotel-acad-walk-pair-01', ACADEMY_WALK_PAIR)}
FRAMES = [2220, 2390, 2530, 2710, 2950, 3220]
PULSE = '900:A:10,1960:A:10,2490:STICK_LEFT:18'
REPLAYS = {
    '01': (RUNS, 3260, FRAMES, PULSE),
    '02': ({'support': ('hotel-acad-walk-s1-02', ACADEMY_WALK_SUPPORT),
            'pair': ('hotel-acad-walk-pair-02', ACADEMY_WALK_PAIR)},
           3620, [2220, 2390, 2505, 2525, 2710, 3050, 3220, 3570], '900:A:10,1960:A:10,2490:STICK_LEFT:42'),
    '03': ({'support': ('hotel-acad-walk-s1-03', ACADEMY_WALK_SUPPORT),
            'pair': ('hotel-acad-walk-pair-03', ACADEMY_WALK_PAIR)},
           3620, [2220, 2390, 2505, 2525, 2710, 3050, 3220, 3570], '900:A:10,1960:A:10,2490:STICK_RIGHT:42'),
}


def read_json(path, cap=16 * 1024):
    raw, _ = bounded(path, cap)
    return json.loads(raw)


def focused_inventory():
    stage = checked_json(ingredient(ACADEMY_WALK_PAIR) / 'receipt.json', 16 * 1024, WALK_SHA)
    spawner, = checked_json(ingredient(EMPTY) / 'receipt.json', 4 * 1024, EMPTY_SHA)['files']
    wrapper, home, away = stage['files']
    if (stage['mounted_source_blocks'] != [2, 6] or stage['profile_mounts_prior_partial_floor'] is not False
            or stage['arrival']['two_original_source_face_ordinals'] != [200, 477]
            or stage['arrival']['hotel_door_basis_horizontal_travel_xz'] != [-1.0, 0.0]
            or tuple(row['logical_path'] for row in (home, away)) != ALIASES
            or stage['door']['logical_path'] != DOOR_PATH or wrapper['logical_path'] != PARENT
            or (spawner['logical_path'], spawner['size'], spawner['sha256']) != (SPAWNER, 123360, SPAWNER_SHA)):
        raise ValueError('academy_walk_exact_staged_contrast_changed')
    return {'support': [stage['door'], stage['support_only_scene'], spawner, home],
            'pair': [stage['door'], wrapper, spawner, home, away]}, away


def authored_controls(revision='01'):
    root = Path(__file__).resolve().parent
    runs, stop, frames, pulse = REPLAYS[revision]
    common = {'stop_frame': stop, 'capture_frames': frames, 'input': pulse, 'trace_reads': True,
              'qa_save_seed': 'supplied-hotel-door-save-01', 'fs_read_ordinal': 1737, 'render_at_1x': True}
    for mode, (run, layer) in runs.items():
        control = read_json(root / f'unified-violet-academy-walk-{mode}-{revision}.json')
        if control != dict(common, label=run, violet_station_asset_ingredient=layer):
            raise ValueError('academy_walk_authored_controls_no_longer_match')


def cover(trace, sizes, absent):
    spans, first = defaultdict(list), {}
    for ordinal, (logical, offset, width, millis) in enumerate(trace_rows(BytesIO(trace)), 1):
        if width and logical == absent:
            raise ValueError('academy_walk_negative_requested_the_absent_collider')
        if logical not in sizes or not width:
            continue
        length = sizes[logical]
        if offset >= length or offset + width > length + (-length % 16):
            raise ValueError('academy_walk_targeted_native_read_exceeds_staged_extent')
        spans[logical].append((offset, width))
        first.setdefault(logical, {'ordinal': ordinal, 'observer_millis': millis})
    return spans, first


def completed_run(run, job, frames):
    profile = read_json(PRIVATE / 'runs' / job / 'profile.json')
    native = read_json(run / 'receipt.json')
    if ((profile['label'], profile['status'], profile['exit_code']) != (job, 'passed', 0)
            or profile['lease_released'] is not True or profile['all_children_exited'] is not True
            or native['exit_code'] != 0 or native['screenshots'] != len(frames)
            or not all(native[key] is True for key in ('known_host_and_game_library', 'staged_romfs_mounted', 'seeded_qa_save',
                                                       'fresh_private_save', 'game_render_series_complete', 'source_romfs_unchanged'))):
        raise ValueError('academy_walk_native_audit_requires_completed_released_run')


def scoped_readback(run, rows, *, absent_row=None, data_root=None):
    data = run / 'data' if data_root is None else data_root
    sizes = {row['logical_path'].encode('ascii'): row['size'] for row in rows}
    if len(sizes) != len(rows):
        raise ValueError('academy_walk_targeted_logical_paths_overlap')
    absent = absent_row['logical_path'].encode('ascii') if absent_row else None
    if absent and (data / absent_row['relative_file']).exists():
        raise ValueError('academy_walk_negative_additive_collider_was_mounted')
    trace = trace_path(run / 'romfs-reads.log')
    raw_trace, _ = bounded(trace, TRACE_LIMIT)
    raw_log, _ = bounded(run / 'game.log', 16 * 1024**2)
    log = raw_log.decode('utf-8', errors='replace')
    if '[input] scripted run: keyboard, mouse and controllers ignored' not in log:
        raise ValueError('academy_walk_scripted_input_isolation_marker_missing')
    spans, first = cover(raw_trace, sizes, absent)
    files = []
    for row in rows:
        path = row['logical_path']
        key = path.encode('ascii')
        size = row['size']
        payload, _ = bounded(data / row['relative_file'], size)
        if len(payload) != size or sha256(payload).hexdigest() != row['sha256']:
            raise ValueError('academy_walk_mounted_exact_payload_changed')
        reached = contiguous_coverage((offset, min(offset + width, size)) for offset, width in spans[key])
        hashed, mismatch = recent_digest_coverage(log, path, payload, set(spans[key]))
        if mismatch:
            raise ValueError('academy_walk_mounted_and_native_logged_digest_disagree')
        files.append({'logical_path': path, 'expected_bytes': size, 'mounted_sha256': row['sha256'],
                      'native_contiguous_read_bytes': reached, 'complete_native_read_range': reached == size,
                      'matching_runtime_digest_bytes': hashed, 'first_read': first.get(key)})
    return {'run': run.name, 'trace_sha256': sha256(raw_trace).hexdigest(), 'files': files,
            'additive_absence_verified': absent is not None, 'all_focused_full_native_ranges': all(row['complete_native_read_range'] for row in files)}


def verify(mode, rows, away, revision='01'):
    runs, _, frames, _ = REPLAYS[revision]
    run = QA / runs[mode][0]
    completed_run(run, f'paldea-unified-violet-academy-walk-{mode}-{revision}', frames)
    return scoped_readback(run, rows, absent_row=away if mode == 'support' else None)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--revision', choices=tuple(REPLAYS), default='01')
    revision = parser.parse_args().revision
    authored_controls(revision)
    rows, away = focused_inventory()
    runs = {mode: verify(mode, files, away, revision) for mode, files in rows.items()}
    print(json.dumps({'source_stage_receipt_sha256': WALK_SHA, 'matched_controls_have_identical_seed_input_and_frames': True,
                      'same_native_focused_reads': runs, 'visual_crossing_or_fall_reviewed': False}), flush=True)
    return 0 if all(row['all_focused_full_native_ranges'] for row in runs.values()) else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (KeyError, OSError, TypeError, ValueError) as error:
        text = str(error)
        print(json.dumps({'academy_walk_runtime_audit_failed': type(error).__name__,
                          'reason': text if text.startswith('academy_walk_') else None}), flush=True)
        raise SystemExit(1) from None
