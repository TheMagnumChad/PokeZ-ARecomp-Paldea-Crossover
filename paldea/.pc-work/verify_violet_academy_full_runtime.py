"""Verify full Academy collider delivery and private checkpoint persistence."""

from hashlib import file_digest
import json
from pathlib import Path

from verify_violet_academy_walk_runtime import EMPTY_SHA, completed_run, read_json, scoped_readback
from violet_scene_academy_full_collision import ALIASES, PARTITION_SHA, TOTAL, admitted_full
from violet_scene_academy_wall_stage import DOOR_PATH, QA, checked_json
from violet_scene_station_assets import ACADEMY_FULL_COLLISION
from za_native_hotel_npc_empty import NAME as EMPTY
from za_native_scene_delivery import ingredient


ROOM_SEED, SAVE, RELOAD = 'supplied-hotel-door-save-01', 'hotel-acad-full-save-01', 'hotel-acad-full-reload-01'
RUNS = {'save': (SAVE, ROOM_SEED, '900:A:10,1960:A:10,2490:STICK_RIGHT:42,3110:X:10,3430:R:10,3750:A:10'),
        'reload': (RELOAD, SAVE, '900:A:10,2520:X:10,2800:B:10')}


def control(mode):
    run, seed, inputs = RUNS[mode]
    path = Path(__file__).with_name(f'unified-violet-academy-full-{mode}-01.json')
    authored = read_json(path)
    if (authored['label'], authored['qa_save_seed'], authored['input'], authored['violet_station_asset_ingredient'],
            authored['trace_reads']) != (run, seed, inputs, ACADEMY_FULL_COLLISION, True):
        raise ValueError('academy_full_native_control_changed')
    return authored


def save_digest(run):
    path = QA / run / 'save/save_0/main'
    before = path.stat()
    if path.resolve(strict=True) != path or not 0 < before.st_size <= 8 * 1024**2:
        raise ValueError('academy_full_private_checkpoint_extent_invalid')
    with path.open('rb') as src:
        digest = file_digest(src, 'sha256').hexdigest()
    if path.stat().st_mtime_ns != before.st_mtime_ns or path.stat().st_size != before.st_size:
        raise ValueError('academy_full_private_checkpoint_changed_during_read')
    return path, (before.st_size, digest)


def main():
    _, manifest = admitted_full()
    spawner, = checked_json(ingredient(EMPTY) / 'receipt.json', 4 * 1024, EMPTY_SHA)['files']
    rows = [*manifest['files'], manifest['door'], spawner]
    if tuple(row['logical_path'] for row in rows if row['logical_path'].endswith('.trcol')) != ALIASES:
        raise ValueError('academy_full_runtime_exact_collision_inventory_changed')
    results = {}
    for mode in RUNS:
        profile = control(mode)
        run = QA / profile['label']
        completed_run(run, f'paldea-unified-violet-academy-full-{mode}-01', profile['capture_frames'])
        observed = scoped_readback(run, rows)
        required = [row for row in observed['files'] if row['logical_path'] != DOOR_PATH or mode == 'save']
        collisions = [row for row in required if row['logical_path'].endswith('.trcol')]
        observed['full_native_collider_read_ranges'] = sum(row['complete_native_read_range'] for row in collisions)
        observed['full_collider_runtime_matching_digest_count'] = sum(row['matching_runtime_digest_bytes'] == row['expected_bytes']
                                                                       for row in collisions)
        observed['required_native_targets_complete'] = all(row['complete_native_read_range'] for row in required)
        results[mode] = observed
    (seed_path, seed), (save_path, saved), (reloaded_path, restored) = map(save_digest, (ROOM_SEED, SAVE, RELOAD))
    if (seed == saved or saved != restored or saved[0] != seed[0]
            or any(left.samefile(right) for left, right in ((seed_path, save_path), (save_path, reloaded_path), (seed_path, reloaded_path)))):
        raise ValueError('academy_full_private_save_and_continue_persistence_unverified')
    print(json.dumps({'sealed_partition_sha256': PARTITION_SHA, 'staged_main_collision_blocks': TOTAL,
                      'exact_checkpoint_changed_from_seed': True, 'independent_reload_matches_committed_checkpoint': True,
                      'checkpoint_bytes': saved[0], 'checkpoint_sha256': saved[1], 'runs': results,
                      'full_academy_contact_or_visual_continuation_verified_by_this_readback': False}), flush=True)
    return 0 if all(row['required_native_targets_complete'] for row in results.values()) else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, KeyError, TypeError, ValueError) as error:
        reason = str(error) if str(error).startswith('academy_') else None
        print(json.dumps({'academy_full_runtime_readback_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
