"""Compare the native Academy travel confirmation with its held prompt."""

from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
import json
import re

from za_academy_independent_scene import JUMP_LANE_RUNS, JUMP_MIRROR_RUNS, JUMP_OBSERVER_RUNS, JUMP_TRAVEL_RUNS, NUMBERED
from za_academy_jump_point import DATA_SHA
from za_native_station_profile_diff import (
    MAX_FRAME_BYTES, MAX_LOG_BYTES, MAX_PROFILE_BYTES, QA, WORK, bounded_bytes, load_control, profile_identity,
    read_profile,
)
from verify_violet_academy_walk_runtime import completed_run


SAMPLE = re.compile(r'^\[x0\] f(\d+) ([0-9a-f]{10}) x0 [0-9a-f]+ lr ([0-9a-f]+)$', re.M)
CONFIRM = '3010:A:10'


def summarize(run, window, entries, histogram):
    trace = bounded_bytes(run / 'game.log', MAX_LOG_BYTES).decode('utf-8', errors='replace').replace('\r\n', '\n')
    calls = defaultdict(list)
    for text_frame, entry, lr in SAMPLE.findall(trace):
        frame = int(text_frame)
        if entry not in entries or not window[0] <= frame < window[1]:
            raise ValueError('A targeted sample was outside the admitted profile')
        calls[(entry, lr)].append(frame)
    if any(sum(len(frames) for (target, _), frames in calls.items() if target == entry)
           != histogram.get(int(entry, 16), 0) for entry in entries):
        raise ValueError('The retained sample counts do not match the targeted entries')
    return [{'entry': entry, 'caller_return': lr, 'count': len(frames),
             'first_frame': min(frames), 'last_frame': max(frames), 'before_confirm': sum(f < 3010 for f in frames)}
            for (entry, lr), frames in sorted(calls.items())]


def compare():
    labels = JUMP_TRAVEL_RUNS[1:]
    trials = [load_control(WORK / f'unified-za-{label}.json') for label in labels]
    (accept, _), (hold, _) = trials
    ignored = {'label', 'input'}
    if ([a['label'] for a, _ in trials] != list(labels)
            or any(accept[key] != hold[key] for key in accept.keys() | hold.keys() if key not in ignored)
            or accept['input'] != f"{hold['input']},{CONFIRM}"
            or 'qa_save_seed' in accept or accept['supplied_save_seed'] != 'lumiose-open-01'):
        raise ValueError('Expected the same supplied checkpoint, confirmed only in the acceptance run')
    window = tuple(accept['function_profile']['frames'])
    entries = accept['function_profile']['entries']
    identities, input_hashes, observations = [], [], {}
    for (control, control_sha), reached in zip(trials, (True, False), strict=True):
        label = control['label']
        path = QA / label
        completed_run(path, f'paldea-unified-za-{label}', control['capture_frames'])
        data = bounded_bytes(path / 'receipt.json', 64 << 10)
        row = json.loads(data)
        identities.append(profile_identity(row, control | {'qa_save_seed': None}, control_sha, window, entries=entries))
        if row['supplied_seed_verified'] is not True or row['staged_romfs_mounted'] is not True:
            raise ValueError('The exact supplied seed or staged native ROMFS was not mounted')
        area = row['academy_area_registry']
        scene = area['independent_scene']
        jump = row['academy_jump_point']
        if (not area['complete_loose_registry_read'] or not jump['delivery']['complete_native_read_range']
                or (scene['complete_scene_paths'], scene['complete_renderer_files'], scene['complete_colliders'])
                != (([NUMBERED], 388, 17) if reached else ([], 0, 0))):
            raise ValueError('The native map branch did not separate complete Academy loading from the held prompt')
        input_hashes.append((area['sha256'], jump['sha256']))
        counts = read_profile(path, window, allow_entry_samples=True)
        observations[label] = {'receipt_sha256': sha256(data).hexdigest(), 'academy_scene_loaded': reached,
                               'profile_sha256': sha256(bounded_bytes(path / 'fnprof.txt', MAX_PROFILE_BYTES)).hexdigest(),
                               'targeted_callers': summarize(path, window, entries, counts),
                               'frames_sha256': {f: sha256(bounded_bytes(path / 'data/build/frames' / f'frame_{f:05}.png',
                                                                        MAX_FRAME_BYTES)).hexdigest()
                                                  for f in control['capture_frames']}}
    if identities[0] != identities[1] or input_hashes[0] != input_hashes[1]:
        raise ValueError('Expected identical staged data, source seed and native hosts in both runs')
    if len({row['frames_sha256'][3000] for row in observations.values()}) != 1:
        raise ValueError('Expected the same displayed confirmation prompt before the input differs')
    print(json.dumps({'observations': observations}, indent=2), flush=True)


def compare_observer(labels, flag):
    modes = 'remap', 'stock', 'hold'
    trials = [load_control(WORK / f'unified-za-{label}.json') for label in labels]
    remap, stock, hold = (control for control, _ in trials)
    if (tuple(control['label'] for control, _ in trials) != labels
            or remap['input'] != f"{hold['input']},{CONFIRM}"
            or stock != remap | {'label': stock['label'], flag: 'stock'}
            or hold != remap | {'label': hold['label'], flag: 'hold', 'input': hold['input']}
            or remap[flag] != 'remap'):
        raise ValueError('Expected only the exact stock table contrast and the held Gare confirmation')
    window = tuple(remap['function_profile']['frames'])
    identities, report = [], {}
    for mode, (control, control_sha) in zip(modes, trials, strict=True):
        label = control['label']
        path = QA / label
        completed_run(path, f'paldea-unified-za-{label}', control['capture_frames'])
        data = bounded_bytes(path / 'receipt.json', 64 << 10)
        run = json.loads(data)
        identities.append(profile_identity(run, control | {'qa_save_seed': None}, control_sha, window))
        jump = run['academy_jump_point']
        academy = run['academy_area_registry']
        scene = academy['independent_scene']
        observer = run[flag]
        counts = read_profile(path, window)
        callback_count = counts.get(0x700023FACC, 0)
        area_request_count = counts.get(0x70002461EC, 0)
        post_request_count = counts.get(0x7000244ECC, 0)
        expected_scene = ([NUMBERED], 388, 17) if mode == 'remap' else ([], 0, 0)
        if (not observer['boot_table_verified'] or not jump['delivery']['complete_native_read_range']
                or observer['native_request_observed'] != (mode == 'remap')
                or bool(callback_count) != (mode != 'hold') or area_request_count != int(mode == 'remap')
                or post_request_count != int(mode != 'hold')
                or (scene['complete_scene_paths'], scene['complete_renderer_files'], scene['complete_colliders'])
                != expected_scene):
            raise ValueError('The exact observer, jump table or native scene did not match its control')
        prompt = path / 'data/build/frames/frame_03000.png'
        report[mode] = {'receipt_sha256': sha256(data).hexdigest(), 'jump_table_sha256': jump['sha256'],
                        'area_registry_sha256': academy['sha256'],
                        'prompt_sha256': sha256(bounded_bytes(prompt, MAX_FRAME_BYTES)).hexdigest(),
                        'academy_scene_loaded': mode == 'remap', 'observer': observer,
                        'callback_count': callback_count, 'area_request_count': area_request_count,
                        'post_request_count': post_request_count}
    if (len(set(identities)) != 1 or len({row['area_registry_sha256'] for row in report.values()}) != 1
            or report['stock']['jump_table_sha256'] != DATA_SHA
            or report['remap']['jump_table_sha256'] in (DATA_SHA, None)
            or report['remap']['jump_table_sha256'] != report['hold']['jump_table_sha256']):
        raise ValueError('The retained host, seed or native staging inputs changed between matched trials')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--observer', action='store_true')
    modes.add_argument('--lane', action='store_true')
    modes.add_argument('--mirror', action='store_true')
    args = parser.parse_args()
    if args.observer:
        compare_observer(JUMP_OBSERVER_RUNS, 'gare_jump_observer')
    elif args.lane:
        compare_observer(JUMP_LANE_RUNS, 'gare_jump_lane')
    elif args.mirror:
        compare_observer(JUMP_MIRROR_RUNS, 'gare_jump_mirror')
    else:
        compare()
