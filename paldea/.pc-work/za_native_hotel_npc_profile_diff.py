"""Compare the private stock Z-A Hotel Naveen hold and Talk profiles."""

from argparse import ArgumentParser
from hashlib import sha256
from heapq import nsmallest
import json
from pathlib import Path

from za_native_field_members import receipt
from za_native_scene_delivery import QA, label
from za_native_station_profile_diff import (
    HEX_SHA, MAX_FRAME_BYTES, WORK, bounded_bytes, load_control, profile_identity, read_profile,
)
from za_native_trace_packs import PRIVATE


WINDOW = (2852, 2935)
EARLY_WINDOW = (2858, 2866)
PROMPT, RESPONSE = 2820, 2900
APPROACH = '900:A:10,2230:STICK_UP:36,2530:RSTICK_RIGHT:78'
TALK_AT, TALK_HOLD = 2860, 10
TALK_PRESS = f'{TALK_AT}:A:{TALK_HOLD}'
BRANCHES = ('hold', 'talk')
REVIEW = PRIVATE / 'za-hotel-npc-profile-review-01.json'
EARLY_REVIEW = PRIVATE / 'za-hotel-npc-early-profile-review-01.json'


def check_controls(hold, talk, window=WINDOW):
    setting_keys = {'stop_frame', 'capture_frames', 'trace_reads', 'qa_save_seed', 'render_at_1x', 'function_profile'}
    if (any(control.keys() != setting_keys | {'label', 'input'} for control in (hold, talk))
            or any(hold[key] != talk[key] for key in setting_keys)):
        raise ValueError('Expected identical stock Hotel QA settings and the same private seed')
    scope = 'early' if window == EARLY_WINDOW else 'profile'
    if ((hold['label'], talk['label']) != tuple(f'hotel-stock-npc-{scope}-{side}-01' for side in BRANCHES)
            or (hold['input'], talk['input']) != (APPROACH, f'{APPROACH},{TALK_PRESS}')):
        raise ValueError('Expected the exact matched approach with only one additional A press in Talk')
    profile = hold['function_profile']
    if (hold['qa_save_seed'] != 'supplied-hotel-save-01' or profile['frames'] != list(window)
            or profile.get('entries', []) or set(profile) - {'frames', 'entries'}
            or not {PROMPT, RESPONSE} <= set(hold['capture_frames'])
            or hold['stop_frame'] <= max(RESPONSE, window[1])):
        raise ValueError('Expected the owned Hotel profile window and both reviewed captures in each controller')
    start, end = window
    released = TALK_AT + TALK_HOLD
    if (not PROMPT < start <= TALK_AT < min(released, end)
            or not (end <= released < RESPONSE if window == EARLY_WINDOW else released < RESPONSE <= end)):
        raise ValueError('The prompt must precede Talk and the reviewed response must follow the release at the expected time')


def check_review(run, control, review, branch):
    if (review['run'] != control['label'] or review['naveen_talk_prompt_observed'] is not True
            or review['naveen_dialogue_observed'] is not (branch == 'talk')):
        raise ValueError('Expected human review of the Naveen prompt and the branch-specific visible response')
    for key, frame in (('prompt', PROMPT), ('response', RESPONSE)):
        image = review[key]
        if image['frame'] != frame or not HEX_SHA.fullmatch(image['sha256']):
            raise ValueError('Expected the exact captured prompt or response frame and SHA-256')
        path = run / 'data' / 'build' / 'frames' / f'frame_{frame:05}.png'
        if sha256(bounded_bytes(path, MAX_FRAME_BYTES)).hexdigest() != image['sha256']:
            raise ValueError('Reviewed screenshot digest changed')


def count_witnesses(hold, talk):
    talk_only = talk.keys() - hold.keys()
    hold_only = hold.keys() - talk.keys()
    increases = [entry for entry in hold.keys() & talk.keys() if talk[entry] > hold[entry]]

    def rows(entries, key, limit):
        return [{'entry': hex(entry), 'hold_count': hold.get(entry, 0), 'talk_count': talk.get(entry, 0)}
                for entry in nsmallest(limit, entries, key=lambda entry: (key(entry), entry))]

    return {'talk_only_entries': len(talk_only), 'hold_only_entries': len(hold_only),
            'shared_entries_with_more_talk_calls': len(increases),
            'talk_only_low_count_sample': rows(talk_only, talk.get, 16),
            'hold_only_low_count_sample': rows(hold_only, hold.get, 8),
            'shared_low_positive_delta_sample': rows(increases, lambda entry: talk[entry] - hold[entry], 8)}


def read_pair(controls, review_path, window):
    check_controls(*(control for control, _ in controls), window=window)
    reviews = receipt(review_path)
    if reviews['hold']['response']['sha256'] == reviews['talk']['response']['sha256']:
        raise ValueError('Expected distinct reviewed screenshots for the two responses')

    runs, identities = [], []
    for branch, (control, digest) in zip(BRANCHES, controls, strict=True):
        run = QA / label(control['label'])
        if run.resolve(strict=True) != run:
            raise ValueError('Expected direct owned run directory')
        run_receipt = receipt(run / 'receipt.json')
        identities.append(profile_identity(run_receipt, control, digest, window))
        check_review(run, control, reviews[branch], branch)
        runs.append(run)
    if identities[0] != identities[1]:
        raise ValueError('Profile trials did not use the same exact seed and native build')

    hold, talk = (read_profile(run, window) for run in runs)
    return hold, talk, identities[0]


def compare_early(early_controls):
    full_controls = [load_control(WORK / f'unified-za-stock-hotel-npc-profile-{side}-01.json') for side in BRANCHES]
    ignored = {'label', 'function_profile'}
    for (early, _), (full, _) in zip(early_controls, full_controls, strict=True):
        if {key: value for key, value in early.items() if key not in ignored} != {
                key: value for key, value in full.items() if key not in ignored}:
            raise ValueError('Early trials must retain the full-window inputs, capture frames and QA settings')
    hold, talk, identity = read_pair(early_controls, EARLY_REVIEW, EARLY_WINDOW)
    full_hold, full_talk, full_identity = read_pair(full_controls, REVIEW, WINDOW)
    if identity != full_identity:
        raise ValueError('Early and full-window pairs used different native builds or copied seeds')

    early_only = talk.keys() - hold.keys()
    full_only = full_talk.keys() - full_hold.keys()
    repeated = early_only & full_only
    sample = nsmallest(8, repeated, key=lambda at: (talk[at], full_talk[at], at))
    return {'early_frames': EARLY_WINDOW, 'full_frames': WINDOW,
            'reviewed_frames': {'prompt': PROMPT, 'response': RESPONSE},
            'talk_response_reviewed_after_early_profile_and_button_release': True,
            'additional_talk_input': TALK_PRESS, 'matched_seed_and_build_across_windows': True,
            'early_hold_entries': len(hold), 'early_talk_entries': len(talk),
            'early_talk_only_entries': len(early_only), 'full_talk_only_entries': len(full_only),
            'talk_only_in_both_windows': len(repeated),
            'repeated_low_count_sample': [{'entry': hex(at), 'early_hold_count': 0, 'early_talk_count': talk[at],
                                           'full_hold_count': 0, 'full_talk_count': full_talk[at]} for at in sample],
            'native_talk_handler_or_call_sequence_verified': False}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--hold-control', type=Path, required=True)
    parser.add_argument('--talk-control', type=Path, required=True)
    parser.add_argument('--early', action='store_true')
    args = parser.parse_args()
    controls = [load_control(path) for path in (args.hold_control, args.talk_control)]
    if args.early:
        print(json.dumps(compare_early(controls), indent=2), flush=True)
        return

    hold, talk, _ = read_pair(controls, REVIEW, WINDOW)
    print(json.dumps({'frames': WINDOW, 'reviewed_frames': {'prompt': PROMPT, 'response': RESPONSE},
                      'additional_talk_input': TALK_PRESS, 'matched_seed_and_build': True,
                      'hold_profile_entry_count': len(hold), 'talk_profile_entry_count': len(talk),
                      **count_witnesses(hold, talk), 'native_talk_handler_or_call_sequence_verified': False},
                     indent=2), flush=True)


if __name__ == '__main__':
    main()
