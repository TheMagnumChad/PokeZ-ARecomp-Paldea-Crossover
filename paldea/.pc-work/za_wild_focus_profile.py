"""Compare the exact stock aim input with the same field sequence at rest."""

from argparse import ArgumentParser
from hashlib import sha256
from heapq import nsmallest
import json

from build_za_hotel_host_clock import PRIVATE, STOCK, STOCK_RECEIPT_SHA, digest, require
from verify_violet_academy_walk_runtime import completed_run
from za_native_archive_audit import BUILD, staged_main_path
from za_native_scene_delivery import QA
from za_native_station_profile_diff import HEX_SHA, MAX_FRAME_BYTES, WORK, bounded_bytes, load_control, profile_identity, read_profile
from za_wild_load_stack import SEED, stock_control


WINDOW = (3320, 3450)
BEFORE = 3330
RESPONSES = (3360, 3400, 3440)
BRANCHES = ('rest', 'aim')
LOCK_INPUT = ',3340:ZL:650'
ANCHORS = {'capture_judge': 0x7000447400, 'capture_target_level_getter': 0x7000E33558,
           'capture_parameter_accessor_candidate': 0x7000446E90}


def validate_capture_anchors():
    report = bounded_bytes(PRIVATE.parent / 'reports/za-rank-config-observation-25.json', 16 << 10)
    require(sha256(report).hexdigest() == '494192a450362011654d74d2b55d3d8d4dfc9bbdff0a3227c32d07d2aa40c682',
            'The retained actual native target observation changed')
    prior = json.loads(report)
    require(all(prior[key] is True for key in ('aim_only_native_preview', 'no_throw_input_supplied',
                                               'target_level_getter_matches_original')), 'Expected the original calculation-only target interface')
    native_record = bounded_bytes(PRIVATE.parent / 'reports/native-record-audit.json', 32 << 10)
    require(sha256(native_record).hexdigest() == 'ed0d5398f845c3686e0e9e35d7859de8abf037e1d9033a55f5eded77baeea250'
            and json.loads(native_record)['actual_build_id'] == BUILD, 'The legacy native calculation is from another game build')
    staged_main_path()


def controls():
    base = stock_control()
    common, suffix = base['input'].rsplit(',', 1)
    require(',' + suffix == LOCK_INPUT, 'The original reviewed stock aim input changed')
    result = []
    for branch, input_script in zip(BRANCHES, (common, base['input']), strict=True):
        label = f'stock-wild-focus-{branch}-01'
        control, pin = load_control(WORK / f'unified-za-{label}.json')
        expected = base | {'label': label, 'input': input_script, 'stop_frame': 3540,
                           'capture_frames': [3260, BEFORE, *RESPONSES, 3470], 'function_profile': {'frames': list(WINDOW)}}
        require(control == expected, 'The pair must use the same stock inputs except the single aim button')
        result.append((control, pin))
    return result


def differences(rest, aim):
    exclusive = aim.keys() - rest.keys()
    rises = [entry for entry in aim.keys() & rest.keys() if aim[entry] > rest[entry]]

    def selected(entries):
        return [{'entry': hex(entry), 'rest_count': rest.get(entry, 0), 'aim_count': aim[entry]}
                for entry in nsmallest(10, entries, key=lambda at: (aim[at] - rest.get(at, 0), at))]

    return {'rest_functions': len(rest), 'aim_functions': len(aim), 'aim_only': len(exclusive),
            'rest_only': len(rest.keys() - aim.keys()), 'shared_with_increased_aim_count': len(rises),
            'aim_only_low_count_sample': selected(exclusive), 'shared_low_positive_delta_sample': selected(rises)}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--response-frame', type=int, choices=RESPONSES, required=True)
    for branch in BRANCHES:
        for name in ('before', 'response'):
            parser.add_argument(f'--{branch}-{name}-sha256', required=True)
    args = parser.parse_args()
    require(all(HEX_SHA.fullmatch(value) for name, value in vars(args).items() if name.endswith('_sha256'))
            and args.rest_response_sha256 != args.aim_response_sha256, 'Expected exact, independently reviewed aim and rest frames')
    build_raw = bounded_bytes(STOCK / 'build-receipt.json', 16 << 10)
    require(sha256(build_raw).hexdigest() == STOCK_RECEIPT_SHA, 'The stock host receipt changed')
    build = json.loads(build_raw)
    profiles = []
    for branch, (control, pin) in zip(BRANCHES, controls(), strict=True):
        label = control['label']
        run = QA / label
        require(run.resolve(strict=True) == run and not (run / 'data/mods').exists(), 'Expected the direct private stock run')
        completed_run(run, f'paldea-unified-za-{label}', control['capture_frames'])
        receipt = json.loads(bounded_bytes(run / 'receipt.json', 16 << 10))
        require(profile_identity(receipt, control, pin, WINDOW) == (SEED, build['host_sha256'], build['library_sha256'])
                and digest(run / 'save/save_0/main') == SEED,
                'Expected the identical stock build and unchanged private save for both profiles')
        for name, frame in (('before', BEFORE), ('response', args.response_frame)):
            path = run / 'data/build/frames' / f'frame_{frame:05d}.png'
            require(sha256(bounded_bytes(path, MAX_FRAME_BYTES)).hexdigest() == getattr(args, f'{branch}_{name}_sha256'),
                    'A reviewed private render changed')
        profiles.append(read_profile(run, WINDOW))
    validate_capture_anchors()
    rest, aim = profiles
    preview_counts = {role: {'rest_count': rest.get(entry, 0), 'aim_count': aim.get(entry, 0)}
                      for role, entry in ANCHORS.items()}
    print(json.dumps({'profile_window': WINDOW, 'reviewed_pre_input_frame': BEFORE, 'reviewed_lock_frame': args.response_frame,
                      'same_stock_checkpoint_and_build': True, **differences(*profiles),
                      'stock_main_guest_build_id': BUILD, 'capture_preview_counts': preview_counts,
                      'actor_identity_or_registration_function_verified': False}), flush=True)


if __name__ == '__main__':
    main()
