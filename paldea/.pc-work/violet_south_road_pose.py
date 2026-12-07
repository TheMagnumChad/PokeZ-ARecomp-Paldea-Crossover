"""Candidate private field-pose replay of the signed Violet road-out controller."""

from argparse import ArgumentParser
from bisect import bisect_left, bisect_right
from hashlib import sha256
from inspect import getsource
import json
from math import dist
import os
from pathlib import Path
import re

import run_violet_reference_qa as ref
import violet_poco_field_present_trace as timing


base = timing.base
ROOT = Path(__file__).resolve().parent
RUN = 'south-road-pose-01'
LUA = ROOT / 'violet_south_road_pose.lua'
LUA_SHA = 'e80d65609c244d5bd7a7ec1853f1e1164a2f26c5a9abf31bd757fcb938c0d64d'
HOLD_SHA = '1b992bfb8d9594fb6b106b3082d82a3791c5782d1d4069bc22758bb0f0130117'
DESKTOP_HELPER_SHA = '2ef7a81619b7e1ee893bb13b10db8417892a3bb46440f123b380a69890e36d46'
CONTROL = ROOT / 'story-violet-reference-open-world-road-out-01.json'
CONTROL_SHA = '18e9b853bc7b888f7482fdffc401ae432fe64690a4b56bd5c8fd9936cea671b9'
ROAD_LABEL = 'paldea-violet-reference-open-world-road-out-01'
ROAD_SHA = '161d696a732ceb7e83b2db7c9e235c0ffc2b9f6090d1bc91a13d97b293f73af9'
ROAD_PROFILE_SHA = '66ad4288edf2c8b9e8d5dc9323c4657c3a9630a3d80e64ebb292f6eb59e8409f'
SCRIPT_SHA = '9e9962413bb8c6ca9c9323df50ec9b0004dc3ab07ddfd784f46bb822421dd04e'
SEED_SHA = '6afc8111c773d6e9bd747436867074e8c3f11fa42db6de89ab5bec826956e010'
SEED_MAIN_SHA = 'e71cb9764f528332e5ee67bc81808abb9fbb3a687d386a9660238356768eea2a'
POCO_SHA = '11a8231bd8666140c74b2d3d3413d29d9aac60d6f0a8498a38a87134f1eec451'
POCO_PROFILE_SHA = 'c4ba9a3347afee3d4457e10da278ddbdfb74dd4d3be6d2c380ce34524776fe2e'
FRAMES = range(1950, 3361, 30)
CAPTURE_CLOCK_MARGIN = 20
EVENT = re.compile(r'\[host\] input: script frame (\d{1,5}) tick (\d{1,5}): (.+)')
MARKER = 'PALDEA_SOUTH_FIELD '
SAMPLE = re.compile(rf'{MARKER}sample=(\d{{1,4}}) prev=(\d{{1,4}}) steady=([01])'
                    rf'(?: prev_xyz={base.XYZ} xyz={base.XYZ})?')
INSTALL = '[host] lua mod:   ' + MARKER + 'installed'


def release(label, digest):
    folder = base.PRIVATE / 'runs' / label
    slot = json.loads(timing.sealed(folder / 'profile.json', 16 * 1024, digest))
    base.require(slot['label'] == label and slot['status'] == 'passed' and slot['exit_code'] == 0
                 and slot['all_children_exited'] is True and slot['lease_released'] is True,
                 'The source observation lacks a clean release.')
    return folder


def authority():
    timing.authority()
    base.require(sha256(getsource(base.isolated_hold).encode('utf-8')).hexdigest() == HOLD_SHA,
                 'The isolated private game log adapter changed.')
    timing.sealed(ref.HELPER, 16 * 1024, DESKTOP_HELPER_SHA)
    poco = release(timing.LABEL, POCO_PROFILE_SHA)
    child = timing.sealed(poco / 'child.log', 16 * 1024, POCO_SHA)
    prior = json.loads(child.splitlines()[-1])
    brackets = [(r['post_flip_before'], r['post_flip_after'], r['marker_repeats'])
                for r in prior['field_pose_brackets']]
    base.require(prior['host_sha256'] == base.HOST_SHA and prior['observer_sha256'] == timing.OBSERVER_SHA
                 and (prior['post_flip_markers'], prior['first_post_flip_counter'], prior['last_post_flip_counter'],
                      prior['unobserved_counters_between_first_and_last']) == (3780, 1, 3780, 0)
                 and (prior['continue_delivery_render_counter'], prior['continue_delivery_game_tick']) == (1051, 2101)
                 and brackets == [(1482, 1483, 6), (1512, 1513, 6)]
                 and prior['ordered_stable_pose_cohorts'] is True and prior['private_source_preserved'] is True,
                 'Unexpected signed KarPur pose timing.')
    release(ROAD_LABEL, ROAD_PROFILE_SHA)
    road = base.PROBE / 'qa/bedroom-route-open-world-road-out-01'
    original = json.loads(timing.sealed(road / 'receipt.json', 64 * 1024, ROAD_SHA))
    control = json.loads(timing.sealed(CONTROL, 8 * 1024, CONTROL_SHA))
    script = ('\n'.join(control['script']) + '\n').encode('ascii')
    profile, source_hashes = ref.sealed_seed(SEED_SHA)
    base.require(original['passed'] is True and original['source_checkpoint_unchanged'] is True
                 and original['checkpoint'] == ref.SUPPLIED_MAIN and original['fresh_copy_of_supplied_main'] is True
                 and original['supplied_seed_receipt_sha256'] == SEED_SHA
                 and original['supplied_main_sha256'] == source_hashes['main'] == SEED_MAIN_SHA
                 and original['script_sha256'] == sha256(script).hexdigest() == SCRIPT_SHA
                 and original['scheduled_inputs'] == control['script'], 'The signed road-out seed or controller changed.')
    return script, profile, source_hashes, timing.sealed(LUA, 8 * 1024, LUA_SHA)


def events(script):
    result = []
    for line in script.decode('ascii').splitlines():
        tick, rest = line.split(' ', 1)
        command, hold = rest.rsplit(' ', 1)
        result.append((int(tick), command, int(hold)))
    return result


def read_trace(log, expected, capture_frames):
    flips, delivery, rows = {}, [], {}
    installed = detach = 0
    for line_no, line in enumerate(log.splitlines()):
        if line.startswith(timing.PRESENT_PREFIX):
            marker = timing.PRESENT.fullmatch(line)
            base.require(marker is not None and int(marker[1]) == len(flips) + 1,
                         'Expected one consecutive KarPur post-flip sequence.')
            flips[int(marker[1])] = line_no
        elif line.startswith('[host] input: script frame '):
            event = EVENT.fullmatch(line)
            base.require(event is not None and len(delivery) < len(expected), 'Unexpected road-out input delivery.')
            scheduled, command, hold = expected[len(delivery)]
            frame, tick = int(event[1]), int(event[2])
            base.require(command == event[3] and scheduled <= tick < scheduled + hold
                         and (not delivery or frame > delivery[-1][1]), 'The signed road-out input sequence changed.')
            delivery.append((line_no, frame, tick))
        elif line == INSTALL:
            installed += 1
        elif line.startswith(MARKER):
            if line == MARKER + 'detached restored=1':
                detach += 1
                continue
            marker = SAMPLE.fullmatch(line)
            base.require(marker is not None, 'A field pose marker or restoration record was invalid.')
            call, prior, steady = map(int, marker.groups()[:3])
            xyz = marker.groups()[3:]
            base.require(90 <= call <= 3600 and call % 15 == 0 and prior in (0, call - 15)
                         and (not steady or prior >= 90) and (xyz[0] is not None) == bool(steady),
                         'A bounded field update ordinal or private pose marker was invalid.')
            if steady:
                values = tuple(map(float, xyz))
                # Each component was rounded to eight decimal places by the Lua log formatter.
                base.require(all(abs(value) <= 1_000_000 for value in values)
                             and dist(values[:3], values[3:]) <= 0.10000002,
                             'A private field pose pair was out of bounds or unstable.')
            signature = (prior, steady, xyz)
            positions, observed = rows.setdefault(call, ([], signature))
            base.require(signature == observed and len(positions) < 6,
                         'Field pose cohorts disagree across observer copies.')
            positions.append(line_no)
    # The capture is queued separately from post-flip logging. Bound the tail and keep
    # the candidate well inside both input edges even with the supervisor poll delay.
    base.require(len(delivery) == len(expected) == 7 and installed in (1, 6) and detach <= installed
                 and all(1 <= frame <= len(flips) for _, frame, _ in delivery)
                 and capture_frames and max(capture_frames) - 1 <= len(flips) <= max(capture_frames) + CAPTURE_CLOCK_MARGIN,
                 'The signed inputs, observer or capture/present series are incomplete.')
    plus, next_task = delivery[-2:]
    flip_lines = list(flips.values())
    candidates = {}
    for call, (current, (previous_call, steady, _)) in sorted(rows.items()):
        if not steady or previous_call not in rows:
            continue
        previous = rows[previous_call][0]
        if len(previous) != len(current) or len(current) != installed or not (
                plus[0] < previous[0] <= previous[-1] < current[0] <= current[-1] < next_task[0]):
            continue
        first = [bisect_left(flip_lines, previous[0]), bisect_right(flip_lines, previous[-1]) + 1]
        second = [bisect_left(flip_lines, current[0]), bisect_right(flip_lines, current[-1]) + 1]
        if not (plus[1] + CAPTURE_CLOCK_MARGIN < first[0] and second[1] + CAPTURE_CLOCK_MARGIN < next_task[1]
                and plus[0] < flips[first[0]] and flips[second[1]] < next_task[0]):
            continue
        for frame in capture_frames:
            if first[1] <= frame <= second[0]:
                candidates[frame] = {'local_capture_counter': frame, 'field_update_ordinals': [previous_call, call],
                                     'post_flip_brackets': [first, second], 'repeats_per_cohort': installed}
    base.require(bool(candidates), 'No stable same-scene pose pair straddled a capture between the real input edges.')
    return {'post_flip_markers': len(flips), 'script_deliveries': len(delivery), 'observer_restore_markers': detach,
            'second_plus': {'render_counter': plus[1], 'game_tick': plus[2]},
            'next_zl': {'render_counter': next_task[1], 'game_tick': next_task[2]},
            'visual_candidates': list(candidates.values()), 'visual_on_foot_review_pending': True}


def run():
    script, profile, source_hashes, lua = authority()
    _, build, exefs, romfs, bound = ref.verify_build('01')
    runtime_index = base.HOST.parent / 'romfs-index.bin'
    base.require(base.HOST.resolve(strict=True) == base.HOST and base.HOST.stat().st_size == 262_993_920
                 and base.sha256(base.HOST) == base.HOST_SHA and runtime_index.resolve(strict=True) == runtime_index
                 and base.sha256(runtime_index) == base.RUNTIME_INDEX_SHA == base.sha256(bound['runtime_romfs_index']),
                 'The proven KarPur host or runtime index changed.')
    out = base.PRIVATE / RUN
    base.require(out.drive.casefold() == 'd:' and out.resolve() == out and not out.exists(),
                 'Expected a fresh private D: road-out destination.')
    out.mkdir()
    for leaf in ('profile', 'frames', 'tmp', 'appdata', 'localappdata', 'mods'):
        (out / leaf).mkdir()
    preserved = ref.copy_native_checkpoint(profile, out / 'profile', sealed_hashes=source_hashes)
    geometry = base.source_stamp(romfs / 'romfs.bin')
    script_path, lua_path = out / 'input.txt', out / 'field-pose.lua'
    script_path.write_bytes(script)
    lua_path.write_bytes(lua)
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith(
        ('LARECOMP_', 'LUMIOSE_', 'LP_', 'TOTK_', 'KARPUR_', 'SDL_', 'PYTHONPATH', 'PYTHONHOME'))}
    env.update(TOTK_BACKGROUND_WINDOW='1', TOTK_INPUT='none', TOTK_AUDIO='none', TOTK_VOLUME='0',
               TOTK_WINDOW_SIZE='960x540', TOTK_FULLSCREEN='0', TOTK_DISCORD_RPC='0', TOTK_LANG='en-US',
               TOTK_POPULATION='switch', TOTK_NO_EXCLUSIVES='0', TOTK_NO_TRADE_EVO='0', TOTK_SHADER_CENSUS='0',
               TOTK_LUA_MOD='1', TOTK_LUA_MOD_FILE=str(lua_path), TOTK_INPUT_SCRIPT=str(script_path),
               TOTK_TRACE='present', TOTK_SHOTS=f'{FRAMES[0]}-{FRAMES[-1]}:{FRAMES.step}',
               TOTK_SHOTS_DIR=str(out / 'frames'), SDL_AUDIODRIVER='dummy', LP_BACKGROUND_DIAGNOSTIC='1',
               LP_EXIT_AFTER_PRESENTS=str(FRAMES[-1] + 30), LP_CALCULATION_ARGUMENT_RETURN='0',
               TOTK_ROMFS_INDEX=str(runtime_index), TOTK_XLATE=str(build / 'totk_xlate.exe'),
               TOTK_SHARED_FONTS=str(bound['font_0'].parent), TOTK_ROMFS_PROOF_DIR=str(out),
               TOTK_MODS_DIR=str(out / 'mods'), TOTK_SHADER_CACHE=str(out / 'shader-cache'),
               TOTK_PIPELINE_CACHE=str(out / 'pipeline-cache.bin'), TEMP=str(out / 'tmp'), TMP=str(out / 'tmp'),
               TMPDIR=str(out / 'tmp'), APPDATA=str(out / 'appdata'), LOCALAPPDATA=str(out / 'localappdata'))
    captures = {frame: out / 'frames' / f'f{frame:05}.png' for frame in FRAMES}
    native = base.isolated_hold([str(base.HOST), '--exefs', str(exefs), '--romfs', str(romfs),
                                 '--profile', str(out / 'profile')], out, env, list(captures.values()), 175)
    raw = base.bounded(out / 'game.log', 16 * 1024**2)[0]
    log = raw.decode('utf-8', errors='replace')
    base.require(native['explicit_private_desktop_requested'] is True
                 and native['global_input_or_desktop_switch'] is False
                 and re.search(r'(?m)^\[host\] log:', log) is None
                 and 'input: disabled (TOTK_INPUT=none)' in log
                 and 'audio: TOTK_AUDIO=none: mixing without a device' in log
                 and script_path.read_bytes() == script and lua_path.read_bytes() == lua
                 and all(base.sha256(path) == digest for path, digest in preserved.items())
                 and base.source_stamp(romfs / 'romfs.bin') == geometry, 'The exact isolated run or source preservation failed.')
    report = read_trace(log, events(script), captures)
    for candidate in report['visual_candidates']:
        frame = captures[candidate['local_capture_counter']]
        base.require(ref.png_complete(frame), 'Candidate capture is incomplete.')
        candidate['capture_sha256'] = base.sha256(frame)
    report.update(kind='violet_south_road_field_pose_candidate', host_sha256=base.HOST_SHA,
                  road_receipt_sha256=ROAD_SHA, seed_receipt_sha256=SEED_SHA, timing_receipt_sha256=POCO_SHA,
                  script_sha256=SCRIPT_SHA, observer_sha256=LUA_SHA,
                  game_log_sha256=sha256(raw).hexdigest(), private_source_preserved=True)
    (out / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight', action='store_true')
    mode.add_argument('--run', action='store_true')
    args = parser.parse_args()
    if args.preflight:
        script, _, _, _ = authority()
        print(json.dumps({'road_receipt_sha256': ROAD_SHA, 'timing_receipt_sha256': POCO_SHA,
                          'signed_input_events': len(events(script)), 'candidate_capture_count': len(FRAMES)}))
    else:
        run()
