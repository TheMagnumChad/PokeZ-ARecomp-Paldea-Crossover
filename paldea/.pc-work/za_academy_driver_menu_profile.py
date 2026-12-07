"""Compare the first native Driver menu presentation with the same held greeting."""

from argparse import ArgumentParser
import json

from verify_violet_academy_walk_runtime import completed_run
from za_academy_driver_choice_presenter import PINS as MENU_PINS, RUN as BASE_MENU, retained_window
from za_academy_driver_decline_profile import SAVE_SHA, checked_registry, frame_digest
from za_academy_driver_message import HISTORIES, TALK
from za_academy_independent_scene import ACTOR_DRIVER_MENU_PROFILE_RUNS as RUNS
from za_native_scene_delivery import QA
from za_native_station_profile_diff import HEX_SHA, WORK, bounded_bytes, count_witnesses, load_control, profile_identity, read_profile
from za_paldea_world_qa import sealed_receipt


WINDOW = (3655, 3771)
CAPTURES = (3650, 3690, 3770)
STOP = 3810
OPEN = ',3660:A:10'
FIRST_OPEN_SHA = '08872c77c465192f0d5614fe8207707faf9f8c8e556cfb91f62e9ff14880c9c5'
REVIEW = WORK / 'za-academy-driver-menu-review-01.json'
AFTER_STATES = ('native_greeting_only', 'native_six_options_visible')


def check_control(control):
    label = control['label']
    talk, talk_sha = load_control(WORK / f'unified-za-{TALK}.json')
    menu, menu_sha = load_control(WORK / f'unified-za-{BASE_MENU}.json')
    suffix = OPEN if label == RUNS[1] else ''
    expected = dict(talk, label=label, stop_frame=STOP, capture_frames=list(CAPTURES), input=talk['input'] + suffix,
                    function_profile={'frames': list(WINDOW), 'entries': []})
    if (label not in RUNS or control != expected or talk_sha != HISTORIES[TALK][0] or menu_sha != MENU_PINS[0]
            or menu['qa_save_seed'] != talk['qa_save_seed'] or menu['input'] != talk['input'] + OPEN):
        raise ValueError('Expected identical signed Driver greeting controls with only one menu-open input')
    retained_window()
    completed_run(QA / BASE_MENU, f'paldea-unified-za-{BASE_MENU}', menu['capture_frames'])
    if frame_digest(QA / BASE_MENU, 3770) != FIRST_OPEN_SHA:
        raise ValueError('The reviewed earliest Driver choice frame changed')
    held = checked_registry(sealed_receipt(TALK, HISTORIES[TALK][1]))
    opened = checked_registry(sealed_receipt(BASE_MENU, MENU_PINS[1]))
    if held['sha256'] != opened['sha256']:
        raise ValueError('The greeting and open menu references do not use the same private Academy registry')
    return held['sha256']


def checked_review(run, review, after, *, captures=CAPTURES, before='native_greeting_only'):
    if set(review) != {'receipt_sha256', 'before', 'after'} or not HEX_SHA.fullmatch(review['receipt_sha256']):
        raise ValueError('Expected the reviewed menu-open or held greeting receipt')
    for marker, frame, state in (('before', captures[0], before), ('after', captures[-1], after)):
        observed = review[marker]
        if (set(observed) != {'frame', 'state', 'sha256'} or (observed['frame'], observed['state']) != (frame, state)
                or not HEX_SHA.fullmatch(observed['sha256']) or frame_digest(run, frame) != observed['sha256']):
            raise ValueError('The reviewed menu-open bracket frame changed or has an unexpected state')


def read_pair():
    review = json.loads(bounded_bytes(REVIEW, 16 << 10))
    if set(review) != set(RUNS) or review[RUNS[0]]['after']['sha256'] == review[RUNS[1]]['after']['sha256']:
        raise ValueError('Expected distinct reviewed held greeting and open menu')
    counts, identities = [], []
    for label, after in zip(RUNS, AFTER_STATES, strict=True):
        control, control_sha = load_control(WORK / f'unified-za-{label}.json')
        registry_sha = check_control(control)
        run = QA / label
        completed_run(run, f'paldea-unified-za-{label}', CAPTURES)
        checked_review(run, review[label], after)
        receipt = sealed_receipt(label, review[label]['receipt_sha256'])
        if checked_registry(receipt)['sha256'] != registry_sha:
            raise ValueError('The private Academy registry changed during menu-open comparison')
        identities.append(profile_identity(receipt, control, control_sha, WINDOW))
        counts.append(read_profile(run, WINDOW))
    if identities[0] != identities[1] or identities[0][0] != SAVE_SHA:
        raise ValueError('The host, guest library or signed Save differs across menu-open controls')
    return counts, identities[0]


def compare():
    counts, _ = read_pair()
    changes = count_witnesses(*counts)
    return {'profile_frames': WINDOW, 'first_open_reference_sha256': FIRST_OPEN_SHA,
            'held_greeting_and_menu_open_reviewed': True, 'same_signed_save_and_stock_build': True,
            'hold_profile_entries': len(counts[0]), 'open_profile_entries': len(counts[1]),
            'menu_open_only_entries': changes['leave_only_entries'], 'hold_only_entries': changes['stay_only_entries'],
            'shared_entries_with_more_open_calls': changes['shared_entries_with_more_leave_calls'],
            'bounded_menu_open_only_entry_sample': changes['leave_only_low_count_sample'],
            'bounded_shared_higher_open_entry_sample': changes['shared_low_positive_delta_sample'],
            'presenter_or_selected_result_binding_verified': False}


def preflight():
    for label in RUNS:
        control, _ = load_control(WORK / f'unified-za-{label}.json')
        check_control(control)
    try:
        check_control(dict(control, input=control['input'] + ',3790:A:10'))
    except ValueError:
        pass
    else:
        raise AssertionError('A selection press was admitted to the menu-open pair')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--preflight', action='store_true')
    if parser.parse_args().preflight:
        preflight()
        print('The two controls match the sealed greeting and open menu. Extra selection input was rejected.')
    else:
        print(json.dumps(compare(), allow_nan=False), flush=True)
