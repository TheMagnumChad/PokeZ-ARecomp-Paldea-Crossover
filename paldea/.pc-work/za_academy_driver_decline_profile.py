"""Compare one exact imported Driver decline against the same still-open native menu."""

from hashlib import sha256
import json

from verify_violet_academy_walk_runtime import completed_run
from za_academy_independent_scene import ACTOR_DRIVER_DECLINE_FOCUS_RUN as FOCUS, ACTOR_DRIVER_DECLINE_PROFILE_RUNS as RUNS
from za_native_scene_delivery import QA
from za_native_station_profile_diff import (
    HEX_SHA, MAX_FRAME_BYTES, WORK, bounded_bytes, count_witnesses, load_control, profile_identity, read_profile,
)
from za_paldea_world_qa import sealed_receipt


FOCUS_CONTROL_SHA = '0fb122bc3fcb4ac66c814d24bfa257b0a2313db0bf9a51e4610a4d093cd67e5b'
FOCUS_RECEIPT_SHA = '58ac1d079f9435ece9b424e971c3a5e44b094cde9338c87ebfedb7c6c43c27a9'
FOCUS_FRAMES = {4190: 'b600340eaa79b5ff3a083789ffcc34b0f906d3766dfaa62c77d0c805e20a941c',
                4350: '9a0baed16b43db631c35d97d2bc6b09e783f5640ec3fe8da5b985464806e994d',
                4850: 'ca8841c156da03a5f80d112388b2c18d4f5a5cbd4af29e903e88c0486283792d'}
SAVE_SHA = 'e07f522daa206fecd28d43155129fba226c967c7754b140e69c170d16ab814f5'
WINDOW, CAPTURES = (4860, 4940), (4850, 5050, 5150)
CONFIRM = ',4880:A:10'
REVIEW = WORK / 'za-academy-driver-decline-review-01.json'
REVIEWS = ('still_open_on_decline', 'decline_response_in_academy')


def frame_digest(run, frame):
    return sha256(bounded_bytes(run / f'data/build/frames/frame_{frame:05}.png', MAX_FRAME_BYTES)).hexdigest()


def checked_registry(receipt):
    registry = receipt['academy_area_registry']
    save = registry['save']
    if (registry['stock_actor_fixture']['passed'] is not True
            or not registry['stock_actor_fixture']['driver_name_control']['driver_outfit_whole_after_placement']
            or registry['independent_scene']['complete_renderer_files'] != 388
            or registry['independent_scene']['complete_colliders'] != 17
            or (save['initial_private_main_sha256'], save['final_private_main_sha256']) != (SAVE_SHA,) * 2
            or not all(save[k] is True for k in ('native_area_id_retained', 'same_ordered_party',
                                                'final_main_matches_input', 'final_native_authentication_verified'))):
        raise ValueError('The original Driver, Academy room or authenticated Save did not reproduce')
    return registry


def check_control(control):
    label = control['label']
    base, digest = load_control(WORK / f'unified-za-{FOCUS}.json')
    suffix = CONFIRM if label == RUNS[1] else ''
    expected = dict(base, label=label, input=base['input'] + suffix, stop_frame=5190, capture_frames=list(CAPTURES),
                    function_profile={'frames': list(WINDOW), 'entries': []})
    if label not in RUNS or digest != FOCUS_CONTROL_SHA or control != expected:
        raise ValueError('Expected the exact verified decline focus replay and at most one scoped A press')
    completed_run(QA / FOCUS, f'paldea-unified-za-{FOCUS}', FOCUS_FRAMES)
    registry = checked_registry(sealed_receipt(FOCUS, FOCUS_RECEIPT_SHA))
    if any(frame_digest(QA / FOCUS, frame) != digest for frame, digest in FOCUS_FRAMES.items()):
        raise ValueError('The reviewed first-row, second-row or exact final decline focus changed')
    return registry


def inspect_review(label, actual, response):
    if (set(actual) != {'receipt_sha256', 'selection', 'response'} or not HEX_SHA.fullmatch(actual['receipt_sha256'])
            or set(actual['selection']) != {'frame', 'sha256', 'state'} or set(actual['response']) != {'frame', 'sha256', 'state'}
            or (actual['selection']['frame'], actual['selection']['state']) != (CAPTURES[0], 'decline_highlighted')
            or actual['response']['frame'] not in CAPTURES[1:] or actual['response']['state'] != response):
        raise ValueError('Expected a reviewed highlight and the observed in-Academy decline response or open-menu hold')
    for image in (actual['selection'], actual['response']):
        if not HEX_SHA.fullmatch(image['sha256']) or frame_digest(QA / label, image['frame']) != image['sha256']:
            raise ValueError('A reviewed Driver choice image changed')


def read_pair():
    review = json.loads(bounded_bytes(REVIEW, 16 << 10))
    if set(review) != set(RUNS) or review[RUNS[0]]['response']['sha256'] == review[RUNS[1]]['response']['sha256']:
        raise ValueError('Expected separate reviewed hold and decline outcomes')
    counts, identities = [], []
    for label, response in zip(RUNS, REVIEWS, strict=True):
        control, digest = load_control(WORK / f'unified-za-{label}.json')
        prior_registry = check_control(control)
        run = QA / label
        completed_run(run, f'paldea-unified-za-{label}', CAPTURES)
        inspect_review(label, review[label], response)
        receipt = sealed_receipt(label, review[label]['receipt_sha256'])
        if checked_registry(receipt)['sha256'] != prior_registry['sha256']:
            raise ValueError('The private Academy registry changed between the matched controls')
        identities.append(profile_identity(receipt, control, digest, WINDOW))
        counts.append(read_profile(run, WINDOW))
    if identities[0] != identities[1] or identities[0][0] != SAVE_SHA:
        raise ValueError('The exact stock build or authenticated seed changed between profiles')
    return counts, identities[0]


def main():
    counts, _ = read_pair()
    delta = count_witnesses(*counts)
    print(json.dumps({'focus_receipt_sha256': FOCUS_RECEIPT_SHA, 'frames': WINDOW,
                      'reviewed_decline_and_hold_verified': True, 'same_stock_build_and_signed_save': True,
                      'hold_entries': len(counts[0]), 'confirm_entries': len(counts[1]),
                      'confirm_only_entries': delta['leave_only_entries'], 'hold_only_entries': delta['stay_only_entries'],
                      'shared_confirm_higher_entries': delta['shared_entries_with_more_leave_calls'],
                      'confirm_only_low_count_sample': delta['leave_only_low_count_sample'],
                      'native_presenter_or_callback_identified': False}, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
