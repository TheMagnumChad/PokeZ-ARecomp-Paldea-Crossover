"""Launch the qualified Synchro preview using staged user-owned inputs on D:."""

from hashlib import sha256
import json
from math import dist, hypot
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

from build_za_hotel_host_clock import PRIVATE, REPO, STOCK, digest, require
from Synchro_preview import KIND, TOWN_CONTROL, earned_fixture, trainer_verified


MAILBOX = PRIVATE.parent / 'mailbox/pc_slot_runner.py'
GAME = PRIVATE / 'world-integration-inputs-01/za'
LIBRARY = STOCK / 'data/extracted/lasgame.dll'
SEED = PRIVATE / 'unified-za-qa/stock-wild-target-01/save'
ROOT = PRIVATE / 'synchro-teaser'
RELEASE = '57'
CORE_RELEASE = '57'
HOST = PRIVATE / f'za-synchro-preview-{RELEASE}'
BUILD = f'paldea-za-synchro-preview-build-{RELEASE}'


def body_samples(log):
    number = r'(-?\d+\.\d+)'
    xyz = ','.join([number] * 3)
    samples = {}
    for frame, role, handle, *coords in re.findall(
            rf'^\[synchro-body\] f(\d+) (controlled|trainer|slot) handle=([0-9a-f]+) p={xyz} m={xyz}$',
            log, re.M):
        values = tuple(float(value) for value in coords)
        if dist(values[:3], values[3:]) > 0.01:
            continue
        samples.setdefault(int(frame), {})[role] = (handle, values[3:])
    return {frame: row for frame, row in samples.items()
            if row.keys() == {'controlled', 'slot', 'trainer'} and row['controlled'] == row['slot']}


def sample_at(samples, frame, lookback=12):
    return samples.get(max((value for value in samples if frame - lookback <= value <= frame), default=-1), {})


def input_windows(control):
    for entry in control['input'].split(','):
        start, body = entry.split(':', 1)
        button, duration = body.rsplit(':', 1)
        yield int(start), button, int(duration)


def verified_battle(log, control):
    inputs = [entry.split(':') for entry in control['input'].split(',')]
    start_right = next(int(frame) for frame, button, _ in inputs if button == 'STICK_90')
    start_left, left_duration = next((int(frame), int(duration)) for frame, button, duration in inputs
                                     if button == 'STICK_270')
    down = next(int(frame) for frame, button, _ in inputs if button == 'DOWN')
    movement_start, movement_turn, movement_end = start_right, start_left - 1, start_left + left_duration
    samples = body_samples(log)
    before = sample_at(samples, movement_start, lookback=24)
    turn, after = (sample_at(samples, frame) for frame in (movement_turn, movement_end))
    if not all((before, turn, after)):
        return False
    actor, origin = before['controlled']
    _, turning = turn['controlled']
    _, returned = after['controlled']
    trainer, trainer_origin = before['trainer']
    if actor == trainer or any(row['controlled'][0] != actor or row['trainer'][0] != trainer or
                               dist(row['trainer'][1], trainer_origin) > 0.05 for row in (turn, after)):
        return False
    if dist(origin, turning) < 2.5 or dist(turning, returned) < 1.25:
        return False
    start = re.search(r'^\[synchro-preview\] f(\d+) start$', log, re.M)
    stop = re.search(r'^\[synchro-preview\] f(\d+) stop$', log, re.M)
    hits = [(int(frame), int(points)) for frame, points in re.findall(
        r'^\[synchro-preview\] f(\d+) wild damage=(\d+)\b', log, re.M)]
    return bool(start and stop and int(start[1]) < movement_start and down <= int(stop[1]) <= down + 1 and
                any(movement_end < frame < down and points > 1 for frame, points in hits))


def verified_roam(log, control):
    samples = body_samples(log)
    inputs = list(input_windows(control))
    movements = [(frame, frame + duration) for frame, button, duration in inputs
                 if button in ('STICK_UP', 'STICK_DOWN') and duration >= 170]
    stops = [frame for frame, button, _ in inputs if button == 'DOWN']
    exits = {int(frame) for frame in re.findall(r'^\[synchro-preview\] f(\d+) stop$', log, re.M)}
    actors = set()
    for (start, end), stop in zip(movements, stops, strict=True):
        before, after, resting = (sample_at(samples, frame) for frame in (start, end + 24, stop - 1))
        if not all((before, after, resting)) or not ({stop, stop + 1} & exits):
            return False
        actor, origin = before['controlled']
        trainer = before['trainer']
        actors.add(actor)
        x, _, z = trainer[1]
        if -715 <= x <= -635 and -985 <= z <= -885:
            return False
        if any(row['controlled'][0] != actor or row['trainer'][0] != trainer[0] or
               dist(row['trainer'][1], trainer[1]) > 0.05 for row in (after, resting)):
            return False
        if dist(origin[::2], after['controlled'][1][::2]) < 10 or dist(
                after['controlled'][1][::2], resting['controlled'][1][::2]) > 0.25:
            return False
    return len(actors) == 2


def verified_flight(log, control, *, grounded_control):
    samples = body_samples(log)
    inputs = list(input_windows(control))
    ascents = [(frame, duration) for frame, button, duration in inputs if button == 'R']
    descent, descent_duration = next((frame, duration) for frame, button, duration in inputs if button == 'L')
    start, climb_duration = ascents[0]
    stops = [frame for frame, button, _ in inputs if button == 'DOWN']
    before, high, lowered, idle = (sample_at(samples, frame) for frame in
                                     (start - 1, descent - 1, descent + descent_duration + 15, stops[0] - 1))
    if not all((before, high, lowered, idle)):
        return False
    actor, p0 = before['controlled']
    _, p1 = high['controlled']
    _, p2 = lowered['controlled']
    _, p3 = idle['controlled']
    flight_verified = (all(row['controlled'][0] == actor for row in (high, lowered, idle)) and
                       p1[1] - p0[1] >= climb_duration * 0.025 and p1[1] - p2[1] >= 1.0 and
                       dist(p0[::2], p1[::2]) >= 10 and dist(p2, p3) <= 0.08)
    if not grounded_control:
        return flight_verified
    grounded_start, held = ascents[1]
    floor, after_hold = (sample_at(samples, frame) for frame in (grounded_start - 1, grounded_start + held))
    return (flight_verified and bool(floor and after_hold) and
            abs(after_hold['controlled'][1][1] - floor['controlled'][1][1]) < 0.45 and
            bool(re.search(r'^\[synchro-control\] f\d+ species=150 form=0 flight=1$', log, re.M)) and
            bool(re.search(r'^\[synchro-control\] f\d+ species=716 form=\d+ flight=0$', log, re.M)))


def attacks_hold_position(log, control):
    samples = body_samples(log)
    inputs = [(int(frame), button, int(duration)) for frame, button, duration in
              (entry.split(':') for entry in control['input'].split(','))]
    start, duration = next((frame, duration) for frame, button, duration in inputs if button == 'STICK_270')
    attack = next(frame for frame, button, _ in inputs if button in ('A', 'X', 'Y') and frame > start + duration)
    stop = next(frame for frame, button, _ in inputs if button == 'DOWN')
    held = [row['controlled'] for frame, row in samples.items() if start + duration + 12 <= frame < stop]
    return (len(held) >= 15 and bool(sample_at(samples, attack)) and bool(sample_at(samples, stop - 1)) and
            all(actor == held[0][0] and dist(position[::2], held[0][1][::2]) <= 0.10
                for actor, position in held))


def verified_camera_battle(log, control):
    start = re.search(r'^\[synchro-preview\] f(\d+) start$', log, re.M)
    stop = re.search(r'^\[synchro-preview\] f(\d+) stop$', log, re.M)
    hits = [(int(frame), int(points)) for frame, points in re.findall(
        r'^\[synchro-preview\] f(\d+) wild damage=(\d+)\b', log, re.M)]
    return bool(start and stop and attacks_hold_position(log, control) and
                sum(int(start[1]) < frame < int(stop[1]) and points > 1 for frame, points in hits) >= 2)


def verified_direction(log):
    samples = body_samples(log)
    facing = {int(frame): (float(x), float(z)) for frame, x, z in re.findall(
        r'^\[synchro-facing\] f(\d+) forward=(-?\d+\.\d+),(-?\d+\.\d+) ', log, re.M)}
    moments = (2340, 2424, 2652, 2724, 2796, 2832, 2880, 2976)
    measured = samples.keys() & facing.keys()
    # The native observer can miss a sample while the movement thread owns the actor lock.
    frames = [max(measured & set(range(moment - 12, moment + 1)), default=-1) for moment in moments]
    if -1 in frames:
        return False
    outbound, further, park, after_a, reversing, reversed, resting, before_exit = frames
    for start, end in ((outbound, further), (reversing, reversed)):
        _, a = samples[start]['controlled']
        _, b = samples[end]['controlled']
        dx, dz = b[0] - a[0], b[2] - a[2]
        x, z = facing[end]
        if hypot(dx, dz) < 1.0 or dx * x + dz * z < 0.95 * hypot(dx, dz):
            return False
    for start, end in ((park, after_a), (resting, before_exit)):
        actor, position = samples[start]['controlled']
        if (samples[end]['controlled'][0] != actor or dist(position, samples[end]['controlled'][1]) > 0.05 or
                dist(facing[start], facing[end]) > 0.04):
            return False
    parked = samples[outbound]['trainer']
    return (dist(samples[park]['controlled'][1], parked[1]) > 50.0 and
            all(sample['trainer'] == parked for f, sample in samples.items() if outbound <= f <= before_exit))


def verified_recall_selection(log):
    start = re.search(r'^\[synchro-preview\] f(\d+) start$', log, re.M)
    stop = re.search(r'^\[synchro-preview\] f(\d+) stop$', log, re.M)
    if not start or not stop:
        return False
    active = [event for frame, event in re.findall(r'^\[synchro-warp\] f(\d+) (.*)$', log, re.M)
              if int(start[1]) <= int(frame) < int(stop[1])]
    return (active.count('barred native recall selection') >= 5 and
            not any(event.startswith(('blocked partner warp command', 'blocked warp particle')) or
                    event.endswith('suppressed=1')
                    for event in active))


def verified_recall_suppression(log):
    start = re.search(r'^\[synchro-preview\] f(\d+) start$', log, re.M)
    stop = re.search(r'^\[synchro-preview\] f(\d+) stop$', log, re.M)
    if not start or not stop:
        return False
    first, last = int(start[1]), int(stop[1])
    effects = [(int(frame), decision) for frame, decision in re.findall(
        r'^\[synchro-warp\] f(\d+) (blocked|allowed) warp particle and attached audio$', log, re.M)]
    submitted_audio = [int(frame) for frame in re.findall(
        r'^\[synchro-warp\] f(\d+) allowed audio PLAY_(?:EW_FIELD_WARP|BA_SYS_POKE_BALL02)$', log, re.M)]
    return ((verified_recall_selection(log) or
             sum(first <= frame < last and action == 'blocked' for frame, action in effects) >= 5) and
            all(action == 'blocked' for frame, action in effects if first <= frame < last) and
            any(frame >= last and action == 'allowed' for frame, action in effects) and
            not any(first <= frame < last for frame in submitted_audio) and
            any(frame >= last for frame in submitted_audio))


def verified_recall_colors(log):
    for effect in ('rim', 'object blend'):
        if len(re.findall(rf'^\[synchro-warp\] f\d+ {effect} target=[0-9a-f]+ suppressed=1$', log, re.M)) < 5:
            return False
    return True


def verified_zygarde_render(log, frames):
    from PIL import Image

    if 'species=718 form=0' not in log or not verified_recall_selection(log):
        return False
    for frame in range(2930, 2948):
        with Image.open(frames / f'frame_{frame:05}.png') as shot:
            w, h = shot.size
            rgb = shot.crop((w * .39, h * .36, w * .61, h * .83)).resize((110, 110)).convert('RGB').tobytes()
            pixels = list(zip(rgb[::3], rgb[1::3], rgb[2::3]))
        # The unpatched flash covered 43–59% of this region with white and left 2% teal.
        if sum(min(rgb) >= 225 for rgb in pixels) >= 0.20 * len(pixels):
            return False
        if sum(g - r > 30 and b - r > 5 for r, g, b in pixels) < 0.05 * len(pixels):
            return False
    return True


def verified_camera_tracking(log):
    starts = re.findall(r'^\[synchro-preview\] f(\d+) start$', log, re.M)
    stops = re.findall(r'^\[synchro-preview\] f(\d+) stop$', log, re.M)
    if len(starts) != 1 or len(stops) != 1:
        return False
    start, stop = int(starts[0]), int(stops[0])
    frames = [start, *(frame for frame in sorted(body_samples(log)) if start < frame < stop), stop]
    return all(b - a <= 24 for a, b in zip(frames, frames[1:]))


def verified_gait(log, control):
    samples = {(int(frame), key): float(value) for frame, key, value, read in re.findall(
        r'^\[synchro-gait\] f(\d+) (move|playback)=([\d.]+) read=([\d.]+)$', log, re.M)
               if value == read}
    windows = list(input_windows(control))
    walk, hold = next((frame, duration) for frame, stick, duration in windows if stick.startswith('ls:'))
    run, run_hold = next((frame, duration) for frame, stick, duration in windows
                         if frame > walk and stick == 'STICK_DOWN')

    def sample(frame, low, high):
        return next((samples[f, 'playback'] for f in range(frame, frame + 3)
                     if low <= samples.get((f, 'move'), -1) <= high and (f, 'playback') in samples), None)

    walk_playback = sample(walk, 0.05, 0.49)
    run_playback = sample(run, 0.51, 1.0)
    return (walk_playback is not None and run_playback is not None and
            0 < walk_playback < run_playback and sample(walk + hold, 0, 0) == 1.0 and
            sample(run + run_hold, 0, 0) == 1.0)


def checked_replay(name, label, host_sha, library_sha, *, job_prefix='paldea-unified-za-synchro-'):
    out = PRIVATE / 'unified-za-qa' / label
    control = PRIVATE / 'unified-za-qa/_ingredients' / f'{label}.json'
    job = json.loads((PRIVATE / 'runs' / (job_prefix + name) / 'profile.json').read_bytes())
    receipt = json.loads((out / 'receipt.json').read_bytes())
    identity = receipt['profile_identity']
    require(job['status'] == 'passed' and job['lease_released'] and job['all_children_exited'] and
            receipt['exit_code'] == 0 and receipt['game_render_series_complete'] and identity['host_sha256'] == host_sha and
            identity['library_sha256'] == library_sha and identity['control_sha256'] == digest(control),
            f'The private {name} replay has not passed with the same teaser build.')
    return out, identity


def checked_imported_attacks(library_sha):
    for case, build, dash in (('912h', '57strike', True), ('912w', '57strike', False),
                              ('906q', '57strike', True), ('906l', '57far', False)):
        host = json.loads((PRIVATE / f'za-synchro-preview-{build}/receipt.json').read_bytes())
        out, _ = checked_replay(case, f'lh-abs-synchro-starter-{case}', host['host_sha256'], library_sha,
                                job_prefix='paldea-synchro-starter-')
        log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
        hits = [(int(frame), int(points)) for frame, points in re.findall(
            r'^\[synchro-preview\] f(\d+) wild damage=(\d+)\b', log, re.M)]
        require(any(3670 < frame < 3810 and points > 1 for frame, points in hits),
                f'Expected an imported move to connect in {case}.')
        if dash:
            require(any(3670 < int(frame) < 3730 and hypot(float(dx), float(dz)) > 0.5
                        for frame, dx, dz in re.findall(
                            r'^\[dash-accepted\] f(\d+) xyz=(-?[\d.]+),-?[\d.]+,(-?[\d.]+)$', log, re.M)),
                    f'Expected forward dash displacement in {case}.')
        if case == '906l':
            row = sample_at(body_samples(log), 3670)
            require(row and dist(row['trainer'][1], row['controlled'][1]) >= 80,
                    'Expected the imported ranged move to start far from the trainer.')


def control_source(host_dir, receipt):
    main = (host_dir / 'main.c').read_bytes()
    input_source = (host_dir / 'input.c').read_bytes()
    require(sha256(main + input_source).hexdigest() == receipt['observer_sha256'],
            'The staged host source failed authentication.')
    pose = b"/* Select the synchronized trainer's animation graph"
    world = b'/* Read-only spatial handoff for the native spawn-distance queries.'
    require(main.count(pose) == main.count(world) == 1 and main.index(pose) < main.index(world),
            'The staged trainer animation boundaries changed.')
    return sha256(main[:main.index(pose)] + main[main.index(world):] + input_source).digest()


def verified_far_return(log, minimum_distance=165, *, exit_at=5680):
    exit_frame = re.search(r'^\[synchro-preview\] f(\d+) stop$', log, re.M)
    if not exit_frame or not exit_at <= int(exit_frame[1]) <= exit_at + 10:
        return False
    last = int(exit_frame[1])
    released = re.search(r'^\[synchro-world\] f(\d+) released parked trainer$', log, re.M)
    retained = re.findall(r'^\[synchro-world\] f(\d+) retained trainer streaming sensor distance=([\d.]+)$',
                          log, re.M)
    samples = body_samples(log)
    parked, far = sample_at(samples, 1610), sample_at(samples, last, lookback=24)
    # Compare the generation handle and allow the same ground-position tolerance as the town replay.
    return bool(released and last <= int(released[1]) <= last + 120 and
                any(int(frame) < last and float(distance) >= minimum_distance for frame, distance in retained) and
                parked and far and parked['trainer'][0] == far['trainer'][0] and
                dist(parked['trainer'][1], far['trainer'][1]) <= 0.05 and
                dist(far['controlled'][1], far['trainer'][1]) >= minimum_distance)


def qualified():
    host_record = json.loads((HOST / 'receipt.json').read_bytes())
    host = HOST / 'lasrecomp.exe'
    build = json.loads((PRIVATE / 'runs' / BUILD / 'profile.json').read_bytes())
    core_dir = PRIVATE / f'za-synchro-preview-{CORE_RELEASE}'
    core_record = json.loads((core_dir / 'receipt.json').read_bytes())
    if CORE_RELEASE != RELEASE:
        require(control_source(HOST, host_record) == control_source(core_dir, core_record),
                'The animation build must preserve the native control code tested by the field replays.')
    battle_release = '55' if CORE_RELEASE in ('56', '57') else CORE_RELEASE
    battle_record = json.loads((PRIVATE / f'za-synchro-preview-{battle_release}' / 'receipt.json').read_bytes())
    unlock_replay = {'41': '41b', '54': '54c', '55': '55c'}.get(battle_release, battle_release)
    label = f'lh-abs-synchro-flag-1-{unlock_replay}'
    control_path = PRIVATE / 'unified-za-qa/_ingredients' / f'{label}.json'
    control = json.loads(control_path.read_bytes())
    test_label = ('paldea-synchro-camera-qualification-55' if battle_release == '55' else
                  f'paldea-unified-za-synchro-unlock-{unlock_replay}')
    test = json.loads((PRIVATE / 'runs' / test_label / 'profile.json').read_bytes())
    run_dir = PRIVATE / 'unified-za-qa' / label
    playback = json.loads((run_dir / 'receipt.json').read_bytes())
    log = (run_dir / 'game.log').read_text(encoding='utf-8', errors='replace')
    identity = playback['profile_identity']
    library_sha = digest(LIBRARY)
    require(host_record['kind'] == core_record['kind'] == KIND and host_record['host_sha256'] == digest(host) and
            battle_record['host_sha256'] == identity['host_sha256'] and
            host_record['expected_unchanged_library_sha256'] == library_sha == identity['library_sha256'] and
            sha256(earned_fixture('absol')[0]).hexdigest() == identity['seed_main_sha256'] and
            digest(control_path) == identity['control_sha256'],
            'The staged teaser host, library, seed or replay changed.')
    require(all(job['status'] == 'passed' and job['lease_released'] and job['all_children_exited']
                for job in (build, test)) and playback['game_render_series_complete'],
            'The hidden teaser replay has not finished.')
    battle_verified = (verified_camera_battle(log, control) if battle_release == '55' else
                       verified_battle(log, control) and attacks_hold_position(log, control))
    require(battle_verified, 'The hidden field battle replay must pass.')
    if CORE_RELEASE in ('56', '57'):
        framing = json.loads((PRIVATE / 'runs/paldea-synchro-framing-qualification-56/profile.json').read_bytes())
        require(framing['status'] == 'passed' and framing['lease_released'] and framing['all_children_exited'],
                'The Synchro lock-on framing test must pass.')
    # The camera updates use earlier qualification for unrelated gameplay routes.
    if CORE_RELEASE == '57':
        checked_imported_attacks(library_sha)
    field_release = '54' if CORE_RELEASE in ('55', '56', '57') else CORE_RELEASE
    assets_release = '54' if RELEASE in ('55', '56', '57') else RELEASE
    field_host = json.loads((PRIVATE / f'za-synchro-preview-{field_release}' / 'receipt.json').read_bytes())
    assets_host = json.loads((PRIVATE / f'za-synchro-preview-{assets_release}' / 'receipt.json').read_bytes())
    trainer_label = f'synchro-royale-trainer-{field_release}'
    trainer_control_path = PRIVATE / 'unified-za-qa/_ingredients' / f'{trainer_label}.json'
    trainer_control = json.loads(trainer_control_path.read_bytes())
    trainer_job = json.loads((PRIVATE / 'runs' / f'paldea-unified-za-{trainer_label}' / 'profile.json').read_bytes())
    trainer_dir = PRIVATE / 'unified-za-qa' / trainer_label
    trainer_replay = json.loads((trainer_dir / 'receipt.json').read_bytes())
    trainer_identity = trainer_replay['profile_identity']
    trainer_log = (trainer_dir / 'game.log').read_text(encoding='utf-8', errors='replace')
    require(trainer_job['status'] == 'passed' and trainer_job['lease_released'] and trainer_job['all_children_exited'] and
            trainer_replay['game_render_series_complete'] and trainer_identity['host_sha256'] == field_host['host_sha256'] and
            trainer_identity['library_sha256'] == identity['library_sha256'] and
            trainer_identity['control_sha256'] == digest(trainer_control_path) and trainer_verified(trainer_log, trainer_control),
            'The qualified trainer-battle replay must pass.')
    town_path = (TOWN_CONTROL if CORE_RELEASE == '15' else
                 PRIVATE / 'unified-za-qa/_ingredients' / f'synchro-town-party-{field_release}.json')
    town_control = json.loads(town_path.read_bytes())
    town_label = town_control['label']
    town_job = json.loads((PRIVATE / 'runs' / f'paldea-unified-za-{town_label}' / 'profile.json').read_bytes())
    town_dir = PRIVATE / 'unified-za-qa' / town_label
    town_replay = json.loads((town_dir / 'receipt.json').read_bytes())
    town_identity = town_replay['profile_identity']
    town_log = (town_dir / 'game.log').read_text(encoding='utf-8', errors='replace')
    require(town_job['status'] == 'passed' and town_job['lease_released'] and town_job['all_children_exited'] and
            town_replay['game_render_series_complete'] and town_identity['host_sha256'] == field_host['host_sha256'] and
            town_identity['library_sha256'] == identity['library_sha256'] and
            town_identity['control_sha256'] == digest(town_path) and verified_roam(town_log, town_control) and
            verified_flight(town_log, town_control, grounded_control=True),
            'The qualified town and flight replay must pass.')
    if int(CORE_RELEASE) >= 41:
        require(verified_gait(town_log, town_control), 'The deployed walk, run and idle inputs must reach the graph.')
    if CORE_RELEASE != '15':
        label = f'synchro-canal-range-{field_release}'
        replay_dir = PRIVATE / 'unified-za-qa' / label
        control_path = PRIVATE / 'unified-za-qa/_ingredients' / f'{label}.json'
        result = json.loads((PRIVATE / 'runs' / f'paldea-unified-za-{label}' / 'profile.json').read_bytes())
        replay = json.loads((replay_dir / 'receipt.json').read_bytes())
        range_log = (replay_dir / 'game.log').read_text(encoding='utf-8', errors='replace')
        require(result['status'] == 'passed' and result['lease_released'] and result['all_children_exited'] and
                replay['game_render_series_complete'] and
                replay['profile_identity']['host_sha256'] == field_host['host_sha256'] and
                replay['profile_identity']['control_sha256'] == digest(control_path) and
                verified_direction(range_log),
                'The Pokémon must turn with both directions and hold its facing when parked beyond follow range.')
        require(verified_recall_suppression(range_log),
                'Recall particles and their audio must be blocked during Synchro and allowed after exit.')
        if int(CORE_RELEASE) >= 47:
            require(verified_recall_selection(range_log), 'The range replay must stop the native recall action.')
        elif int(RELEASE) >= 32:
            require(verified_recall_colors(range_log), 'Both native recall color effects must be suppressed.')
        if int(CORE_RELEASE) >= 41:
            require(verified_camera_tracking(range_log), 'The canal camera must follow the controlled Pokémon.')
    if int(RELEASE) >= 32:
        from Synchro_presentation import HOLD_POSE, OBJECT, PARTICLE, START_POSE

        presentation, _ = checked_replay(f'fx-{assets_release}b', f'lh-abs-synchro-fx-{assets_release}a',
                                         assets_host['host_sha256'], library_sha)
        trace = (presentation / 'romfs-reads.log').read_text(encoding='utf-8', errors='replace')
        pose_log = (presentation / 'game.log').read_text(encoding='utf-8', errors='replace')
        require(OBJECT in trace and PARTICLE in trace and 'start owner=' in pose_log and 'end owner=' in pose_log,
                'The Violet start effect must pass on the teaser build.')
        require(f'{START_POSE}.tranm' in trace and f'{HOLD_POSE}.tranm' in trace and
                'category=2' in pose_log and 'category=0' in pose_log,
                'The Violet trainer pose must pass on the teaser build.')
        box_dir, boxes = checked_replay(f'box-{assets_release}c', f'lh-abs-synchro-box-{assets_release}c',
                                        assets_host['host_sha256'], library_sha)
        require(digest(box_dir / 'save/save_0/main') == boxes['seed_main_sha256'],
                'The authenticated save from the Paldea box replay changed.')
        from Synchro_treads import PORTRAIT_SHA, normal_portrait
        normal_portrait()
        mounted = json.loads((box_dir / 'vp-mounts.json').read_bytes())['own_files']
        require(any(path.endswith('/icon/pm1090_00_00_00_0.bntx') and sha == PORTRAIT_SHA
                    for path, _, sha, _ in mounted), 'The box replay must use the supplied Iron Treads portrait.')
    if int(RELEASE) >= 41:
        moon_dir, moon = checked_replay(f'box-{assets_release}moon2', f'lh-abs-synchro-box-{assets_release}moon2',
                                        assets_host['host_sha256'], library_sha)
        require(moon['seed_main_sha256'] == boxes['seed_main_sha256'],
                'The Roaring Moon replay must use the same teaser save.')
        reads = (moon_dir / 'romfs-reads.log').read_text(encoding='utf-8', errors='replace')
        require(all(f'pm1089_00_00_body_{suffix}_alb.bntx' in reads for suffix in ('a', 'b')),
                'The deployed Roaring Moon must load both recovered body textures.')
    if int(RELEASE) >= 47:
        flash_dir, _ = checked_replay(f'zygarde-dense-{assets_release}', f'synchro-zygarde-dense-{assets_release}',
                                       assets_host['host_sha256'], library_sha)
        require(verified_zygarde_render((flash_dir / 'game.log').read_text(encoding='utf-8', errors='replace'),
                                        flash_dir / 'data/build/frames'),
                'The controlled Zygarde must retain its normal colors through the recall distance.')
        quaquaval_dir, quaquaval = checked_replay(f'box-{assets_release}qua2', f'lh-abs-synchro-box-{assets_release}qua2',
                                                  assets_host['host_sha256'], library_sha)
        require(quaquaval['seed_main_sha256'] == boxes['seed_main_sha256'],
                'The Quaquaval replay must use the same teaser save.')
        reads = (quaquaval_dir / 'romfs-reads.log').read_text(encoding='utf-8', errors='replace')
        require(all(f'pm1018_00_00_body_{suffix}_alb.bntx' in reads for suffix in ('a', 'b')),
                'The deployed Quaquaval must load both recovered body textures.')
    return host


def inside(label):
    from AJ_W7_sv_registration_boot import checked_overlay, mount

    require(re.fullmatch(r'synchro-teaser-[0-9a-f]{12}', label), 'Invalid teaser session label.')
    host = qualified()
    session = ROOT / label
    session.mkdir()
    shutil.copytree(SEED, session / 'save')
    save = session / 'save/save_0/main'
    fixture, original = earned_fixture('absol')
    require(save.read_bytes() == original and save.stat().st_nlink == 1,
            'Expected an independent copy of the teaser save.')
    if int(RELEASE) >= 32:
        from Synchro_box import box_fixture, mount_models
        fixture = box_fixture(fixture, english=True)
    save.write_bytes(fixture)
    (session / 'data/build').mkdir(parents=True)
    mount(session / 'data', *checked_overlay())
    (session / 'data-home').mkdir()
    settings = session / 'settings.ini'
    defaults = (REPO / 'tools/za/za-default.ini').read_text(encoding='utf-8')
    settings.write_text(defaults.replace('language = auto', 'language = en-US'), encoding='utf-8')
    runtime = json.loads((REPO / 'crossover.local.json').read_text(encoding='utf-8-sig'))
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith(
           ('LARECOMP_', 'LUMIOSE_', 'LP_', 'TOTK_', 'SDL_', 'PYTHONPATH', 'PYTHONHOME'))}
    env.update(
        PATH=str(Path(runtime['za_ucrt']) / 'bin') + os.pathsep + env.get('PATH', ''),
        LARECOMP_NO_LAUNCHER='1', LARECOMP_NO_UPDATE_CHECK='1', LARECOMP_MG_OFFLINE='1',
        LARECOMP_DATA_ROOT=str(session / 'data'), LARECOMP_DATA_HOME=str(session / 'data-home'),
        LARECOMP_SAVE_DIR=str(session / 'save'), LARECOMP_SETTINGS=str(settings),
        LARECOMP_GAME_LIB=str(LIBRARY), LARECOMP_WINDOW='1280x720',
    )
    if int(RELEASE) >= 32:
        from Synchro_presentation import mount as mount_presentation
        mount_models(session / 'data')
        mount_presentation(session / 'data', env)
    with (session / 'play.log').open('xb') as log:
        return subprocess.call([str(host), '--play', str(GAME)], cwd=REPO, env=env, stdout=log, stderr=log)


def main():
    if sys.argv[1:2] == ['--inside'] and len(sys.argv) == 3:
        return inside(sys.argv[2])
    qualified()
    if sys.argv[1:] == ['--check']:
        print('Synchro teaser verified in town, in flight, and in wild and trainer battles. Recall suppression verified.')
        return 0
    require(len(sys.argv) == 1, 'Unexpected Synchro teaser argument.')
    ROOT.mkdir(exist_ok=True)
    label = 'synchro-teaser-' + uuid.uuid4().hex[:12]
    spec = ROOT / f'{label}-spec.json'
    launcher = Path(__file__).resolve()
    with spec.open('x', encoding='utf-8') as stream:
        json.dump({
            'label': label, 'purpose': 'User-launched Synchro teaser',
            'cwd': str(launcher.parent), 'timeout_seconds': 3600,
            'command': [sys.executable, '-B', str(launcher), '--inside', label],
        }, stream)
    print('Starting the teaser under the shared local game lock. Close the game when finished.', flush=True)
    print('The window can stay black for 30–45 seconds while the game indexes the Pokémon models.', flush=True)
    print('Continue, select a party Pokémon, and send it out. Hold D-pad Up to Synchro.')
    print('Use the left stick to steer. Hold ZL and use the face buttons for moves in a wild encounter.')
    print('For flying or levitating Pokémon, R ascends and L descends. D-pad Down exits Synchro.', flush=True)
    if int(RELEASE) >= 32:
        print('Sprigatito, Fuecoco, Quaxly, Quaquaval, Roaring Moon, Great Tusk, and Iron Treads are in Box 20.', flush=True)
    log_path = ROOT / label / 'play.log'
    with subprocess.Popen([sys.executable, '-B', str(MAILBOX), str(spec)]) as slot:
        while True:
            try:
                return slot.wait(timeout=1)
            except subprocess.TimeoutExpired:
                if not log_path.is_file():
                    continue
                with log_path.open('rb') as log:
                    if any(line.startswith(b'[fs] romfs index:') for line in log):
                        break
        print('Pokémon models indexed. The title screen is loading.', flush=True)
        return slot.wait()


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as error:
        print(f'Synchro teaser unavailable. {error}', file=sys.stderr)
        raise SystemExit(1)
