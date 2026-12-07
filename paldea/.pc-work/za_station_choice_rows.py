"""Read Stay and Adieu from the existing native choice getter in a matched Station pair."""

from argparse import ArgumentParser
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json

from build_za_hotel_host_clock import require
from za_academy_choice_observer import GETTER_ENTRY, GETTER_ENV, getter_readback, host
from za_menu_presenter_stack_live import adapted_runner
from za_native_home_camera_observer import HELPER, HELPER_SHA, RUNNER, seal
from za_native_scene_delivery import QA
from za_native_station_profile_diff import MAX_LOG_BYTES, WORK, bounded_bytes, load_control, profile_identity, read_profile
from za_paldea_world_qa import sealed_receipt
from za_station_menu_profile import CONFIRM_PINS, compare_confirmations


WINDOW = (4180, 4550)
CONFIRM, OBSERVER_STOP = 4320, 4480
CHOICES = {'stay': 0, 'leave': 1}
ISOLATION = ('LARECOMP_HIDDEN', 'LARECOMP_NO_USER_INPUT', 'LARECOMP_NO_AUDIO', 'LARECOMP_NO_MOVIE_AUDIO',
             'LARECOMP_NO_UPDATE_CHECK', 'LARECOMP_MG_OFFLINE')


def references():
    evidence = compare_confirmations()
    require((tuple(evidence['station_confirmation_window']), evidence['station_confirm_frame']) == (WINDOW, CONFIRM),
            'The reviewed native Station choice timing changed')
    result = {}
    for case, receipt_sha in CONFIRM_PINS.items():
        label = f'supplied-station-{case}-05'
        control, pin = load_control(WORK / f'unified-za-{label}.json')
        signed_seed, _, library = profile_identity(sealed_receipt(label, receipt_sha), control, pin, WINDOW)
        require(read_profile(QA / label, WINDOW).get(GETTER_ENTRY) == 1,
                'Expected one original row getter in each reviewed native choice')
        result[case] = control, signed_seed, library
    return result


def qualified(log, count, case):
    samples = getter_readback(log, (WINDOW[0], OBSERVER_STOP), CONFIRM, count)
    require(count == len(samples) == 1 and samples[0]['result_category'] == CHOICES[case],
            'The native getter did not reconcile the reviewed Station selection')
    return samples[0]


def run(case):
    original, seed, library = references()[case]
    executable, private_library, build_sha = host(getter=True)
    require(private_library == library, 'The previously released getter host and Station use different guest modules')
    label = f'station-choice-row-{case}-01'
    control = original | {'label': label}
    raw = (json.dumps(control, indent=2) + '\n').encode('utf-8')
    pin = sha256(raw).hexdigest()
    root = QA / label

    def admit(path, host_sha, identity, env):
        require((path, host_sha) == executable and GETTER_ENV not in env and all(env.get(key) == '1' for key in ISOLATION)
                and (identity['seed_main_sha256'], identity['control_sha256']) == (seed, pin)
                and env.get('LARECOMP_INPUT') == original['input'] and not env.get('LARECOMP_FNPROF_X0')
                and env.get('LARECOMP_FNPROF') == '4180:4550', 'The private Station choice launch changed')
        env[GETTER_ENV] = 'major'  # This released observer arm already covers the Station confirm window.

    bindings = {'__name__': 'private_station_choice_rows', '_menu_stack_control': raw, '_menu_stack_host': executable,
                '_menu_stack_library': library, '_menu_stack_admit': admit,
                '_menu_stack_helper': seal(HELPER, HELPER_SHA, 128 << 10).decode('utf-8')}
    exec(compile(adapted_runner(), str(RUNNER), 'exec'), bindings)
    with redirect_stdout(StringIO()):
        require(bindings['main']() == 0, 'The hidden Station choice replay did not complete')
    receipt = bounded_bytes(root / 'receipt.json', 96 << 10)
    native = json.loads(receipt)
    require(profile_identity(native, control, pin, WINDOW) == (seed, executable[1], library),
            'The Station replay did not keep the same seed and original guest library')
    require(sha256(bounded_bytes(root / 'save/save_0/main', 8 << 20)).hexdigest() == seed,
            'The read-only Station choice replay changed the private main')
    count = read_profile(root, WINDOW).get(GETTER_ENTRY, 0)
    log = bounded_bytes(root / 'game.log', MAX_LOG_BYTES).decode('utf-8', errors='replace')
    sample = qualified(log, count, case)
    return {'case': case, 'reference_receipt_sha256': CONFIRM_PINS[case], 'build_receipt_sha256': build_sha,
            'native_receipt_sha256': sha256(receipt).hexdigest(), 'guest_library_sha256': library,
            'seed_unchanged': True, 'native_getter': sample, 'station_visual_review_needed': True,
            'academy_scene_request_verified': False}


def preflight():
    references()
    host(getter=True)
    compile(adapted_runner(), str(RUNNER), 'exec')
    log = '[qa-acad-getter] installed 1\n[qa-acad-getter] frame 4326 result 1\n'
    assert qualified(log, 1, 'leave')['result_category'] == 1
    try:
        qualified(log, 1, 'stay')
    except ValueError:
        pass
    else:
        raise AssertionError('An Adieu row passed the Stay gate')
    print('Both sealed Station references, unchanged getter host, and opposite-row refusal passed.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--run', choices=CHOICES)
    mode.add_argument('--preflight', action='store_true')
    args = cli.parse_args()
    if args.preflight:
        preflight()
    else:
        print(json.dumps(run(args.run), separators=(',', ':')), flush=True)
