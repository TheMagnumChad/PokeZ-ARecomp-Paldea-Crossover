"""Compare three sealed station call constants to the original platform and corridor save records."""

from hashlib import sha256
import json
from math import hypot, isfinite
from struct import pack, unpack

from za_native_hotel_save_location_token import CONTROLS, headers, launcher_contract, reviewed_control, small_payload
from za_native_hotel_saved_pose_compare import SAVE_SIZE, location_key, sealed_mains
from za_native_instance_owner_inventory import pinned
from za_native_scene_delivery import QA
from za_native_station_blua_area_argument import (
    EVENT, SINGLE_SHA, USE_SHA, accepted_fixed_call, accepted_inputs, accepted_single_result, inspected_members,
)
from za_native_station_profile_diff import MAX_FRAME_BYTES, WORK, bounded_bytes, load_control
from za_native_station_save_location_token import STATION, corridor_path, same_shape
from za_native_trace_packs import PRIVATE


PROVENANCE_JOB = 'paldea-unified-za-station-blua-argument-provenance-01'
PROVENANCE_SHA = '47696649718df71ca2fceb3d8acd8fcb0bc3548fe67a358a85571eaff528ad85'
OPENING_CONTROL_SHA = '5eda140a976b1ed16d3da2315f7aaeb1dd8209dd44fe0bfed659a9d7fd268f2f'
OPENING_RECEIPT_SHA = '3bf03a65dd8141a09ae6ace5a782278aa1bbf1b21e34337e0ac516c51b21cc59'
OPENING_FRAME_SHA = 'c5360012b6cf25ccfd915a6f519094beaf0e6a721c4c133b179f33ce6bbda5dc'
OPENING_MAIN_SHA = '5945acb12113f99e26f227cf89e59c38210117b5d50859152f52be91e69c0344'
CORRIDOR_MAIN_SHA = 'd404e00e743a3bcbc1917b337c785b1ccb1bf45d243b2b8a632e76c5fdcd882e'
POSITION_OFFSET, POSITION_WIDTH = 32, 12


def accepted_numeric_sources(prior, call):
    run = PRIVATE / 'runs' / PROVENANCE_JOB
    release = json.loads(bounded_bytes(run / 'profile.json', 64 << 10))
    actual = pinned(run / 'child.log', PROVENANCE_SHA)
    sources = [{'argument_position_1_based': at, 'provenance': 'tagged_numeric_constant' if at < 5 else 'immediate_numeric'}
               for at in range(2, 8)]
    expected = {'station_argument_receipt_sha256': SINGLE_SHA, 'member_sha256': prior[EVENT]['decoded_sha256'],
                'literal_consumption': call, 'single_use_receipt_sha256': USE_SHA,
                'remaining_argument_provenance': sources, 'registration_or_delegate_verified': False,
                'native_incoming_consumer_verified': False, 'bytecode_executed_or_words_emitted': False}
    if ((release['label'], release['status'], release['exit_code']) != (PROVENANCE_JOB, 'passed', 0)
            or not all(release[key] is True for key in ('all_children_exited', 'lease_released')) or actual != expected):
        raise ValueError('The sealed station argument provenance did not reproduce')
    return sources


def opening_path():
    control, digest = load_control(WORK / 'unified-za-open-05.json')
    steps = [step.split(':') for step in control['input'].split(',')]
    if (digest != OPENING_CONTROL_SHA or control['label'] != 'opening-05' or 12830 not in control['capture_frames']
            or set(control) != {'label', 'stop_frame', 'capture_frames', 'input', 'trace_reads'}
            or max(int(tick) for tick, action, _ in steps if action != 'A') != 2060):
        raise ValueError('Expected the same stock opening and stationary platform witness')
    run = QA / control['label']
    native = pinned(run / 'receipt.json', OPENING_RECEIPT_SHA)
    if (native['exit_code'] != 0 or native.get('seeded_qa_save', False) is not False
            or native['global_input_or_desktop_switch'] is not False or (run / 'data/mods').exists()
            or not all(native[key] is True for key in ('fresh_private_save', 'known_host_and_game_library', 'staged_romfs_mounted',
                       'source_romfs_unchanged', 'game_render_series_complete', 'explicit_private_desktop_requested'))):
        raise ValueError('Expected the exact fresh stock opening run')
    frame = run / 'data/build/frames/frame_12830.png'
    if sha256(bounded_bytes(frame, MAX_FRAME_BYTES)).hexdigest() != OPENING_FRAME_SHA:
        raise ValueError('The reviewed platform capture changed')
    return run / 'save/save_0/main'


def station_words(mains, key, contract):
    records = [headers(raw, contract)[1].get(key) for raw in mains]
    if not all(map(same_shape, records)):
        return None
    paired = tuple(zip(mains, records, strict=True))
    pad = contract[0]
    if any(small_payload(raw, key, row._replace(width=len(STATION)), pad) != STATION for raw, row in paired):
        return None
    return tuple(small_payload(raw, key, row._replace(offset=row.offset + POSITION_OFFSET, width=POSITION_WIDTH,
                                                       stream_offset=row.stream_offset + POSITION_OFFSET), pad)
                 for raw, row in paired)


def same_order_compare(numbers, saved_words):
    if (len(numbers) != 3 or any(not isfinite(value) or (type(value) is int and int(float(value)) != value)
                                 for value in numbers)):
        raise ValueError('The three tagged numeric sources are outside the unambiguous finite conversion scope')
    try:
        rounded = pack('<3f', *numbers)
    except OverflowError:
        raise ValueError('A tagged number exceeds the saved float32 comparison range') from None
    expected = unpack('<3f', rounded)
    result = {}
    for role, word_bytes in zip(('first_arrival', 'moved_corridor'), saved_words, strict=True):
        saved = unpack('<3f', word_bytes)
        if not all(map(isfinite, saved)) or not all(map(isfinite, expected)):
            raise ValueError('The exact pose comparison is not finite')
        result[role] = {'exact_float32_match': word_bytes == rounded,
                        'euclidean_difference': hypot(*(a - b for a, b in zip(expected, saved, strict=True)))}
    return result


def main():
    prior = accepted_inputs()
    expected = accepted_single_result(prior)
    call = accepted_fixed_call(prior)
    sources = accepted_numeric_sources(prior, call)
    mains = list(sealed_mains(((opening_path(), OPENING_MAIN_SHA), (corridor_path(), CORRIDOR_MAIN_SHA)),
                             expected_size=SAVE_SIZE))
    contract = launcher_contract()
    controls = [reviewed_control(i, case) for i, case in enumerate(CONTROLS)]
    key = location_key(list(sealed_mains(controls)), contract)
    saved = station_words(mains, key, contract)
    if saved is None:
        print(json.dumps({'same_station_record_in_both': False, 'compared': False}), flush=True)
        return
    candidates = []
    observed, = inspected_members(prior, single_use=True, argument_provenance=True, numeric_arguments=candidates.append)
    if (observed.pop('literal_consumption') != call or observed.pop('remaining_argument_provenance') != sources
            or observed != expected or len(candidates) != 1):
        raise ValueError('Expected exactly the one previously admitted call and three tagged sources')
    print(json.dumps({'same_station_record_in_both': True, 'compared': True,
                      **same_order_compare(candidates[0], saved)}, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
