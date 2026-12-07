"""Check the same saved-position words after the isolated station opening test."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from math import hypot, isfinite
from struct import pack, unpack

from za_native_hotel_save_location_token import CONTROLS, launcher_contract, reviewed_control
from za_native_hotel_saved_pose_compare import SAVE_SIZE, location_key, sealed_mains
from za_native_instance_owner_inventory import pinned
from za_native_scene_delivery import QA
from za_native_station_blua_event_qa import RUN, check_control
from za_native_station_blua_saved_position import OPENING_MAIN_SHA, opening_path, station_words
from za_native_station_profile_diff import HEX_SHA, MAX_FRAME_BYTES, WORK, bounded_bytes, load_control
from za_native_trace_packs import PRIVATE


def position_difference(saved):
    first, second = saved
    before, after = (unpack('<3f', words) for words in saved)
    if not all(map(isfinite, (*before, *after))):
        raise ValueError('Expected finite saved-position words in both sealed profiles')
    return {'changed_float32_words': [first[at:at + 4] != second[at:at + 4] for at in (0, 4, 8)],
            'euclidean_difference': hypot(*(a - b for a, b in zip(after, before, strict=True)))}


def compare(receipt_sha, frame_sha, main_sha):
    if any(HEX_SHA.fullmatch(digest) is None for digest in (receipt_sha, frame_sha, main_sha)):
        raise ValueError('Expected the three exact reviewed private replay digests')
    control, _ = load_control(WORK / f'unified-za-{RUN}.json')
    check_control(control)
    job = f'paldea-unified-za-{RUN}'
    profile = json.loads(bounded_bytes(PRIVATE / 'runs' / job / 'profile.json', 64 << 10))
    variant = QA / RUN
    native = pinned(variant / 'receipt.json', receipt_sha)
    if ((profile['label'], profile['exit_code'], profile['status']) != (job, 0, 'passed')
            or not all(profile[key] is True for key in ('lease_released', 'all_children_exited'))
            or native['exit_code'] != 0 or native['screenshots'] != len(control['capture_frames'])
            or native['seeded_qa_save'] is not False or native['global_input_or_desktop_switch'] is not False
            or not all(native[key] is True for key in ('game_render_series_complete', 'fresh_private_save',
                       'source_romfs_unchanged', 'known_host_and_game_library', 'explicit_private_desktop_requested'))
            or native['station_event_constant_delivery']['passed'] is not True):
        raise ValueError('Expected the complete isolated opening and exact native archive delivery')
    frame = variant / 'data/build/frames/frame_12830.png'
    if sha256(bounded_bytes(frame, MAX_FRAME_BYTES)).hexdigest() != frame_sha:
        raise ValueError('The reviewed variant platform capture changed')
    pair = list(sealed_mains(((opening_path(), OPENING_MAIN_SHA), (variant / 'save/save_0/main', main_sha)),
                             expected_size=SAVE_SIZE))
    contract = launcher_contract()
    initial = [reviewed_control(i, case) for i, case in enumerate(CONTROLS)]
    key = location_key(list(sealed_mains(initial)), contract)
    saved = station_words(pair, key, contract)
    report = {'same_station_record_in_both': saved is not None, 'compared': saved is not None}
    if saved is not None:
        report.update(position_difference(saved))
    print(json.dumps(report, allow_nan=False), flush=True)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--receipt')
    cli.add_argument('--frame')
    cli.add_argument('--main')
    cli.add_argument('--self-test', action='store_true')
    args = cli.parse_args()
    if args.self_test:
        start = pack('<3f', 1., -5., 8.)
        assert position_difference((start, start))['euclidean_difference'] == 0
        end = pack('<3f', 1., -3., 8.)
        assert position_difference((start, end)) == {'changed_float32_words': [False, True, False],
                                                      'euclidean_difference': 2.0}
        print('Exact same-position and single-word shift checks passed.')
    elif any(value is None for value in (args.receipt, args.frame, args.main)):
        cli.error('Expected all three reviewed replay digests')
    else:
        compare(args.receipt, args.frame, args.main)
