"""Compare the saved pose after the same 2F arrival with one local ExitPoint edit."""

from argparse import ArgumentParser
import json

from verify_violet_academy_walk_runtime import scoped_readback
from za_native_hotel_2f_display_point import EXIT_LABEL, PATH
from za_native_hotel_elevator_2f_saved_token import ARRIVAL_FRAME, FORWARD_JOB, FORWARD_REPORT_SHA, RUN, SOURCE_2F_MAIN_SHA, TARGET
from za_native_hotel_elevator_2f_scene import EXACT_CHILD_SHA
from za_native_hotel_save_location_token import CONTROLS, headers, launcher_contract, reviewed_control, small_payload
from za_native_hotel_saved_pose_compare import (
    SAVE_SIZE, checked_pose_run, location_key, pose_f32_deltas, record_changed_spans, released_report, sealed_mains,
    vector_summary,
)
from za_native_scene_delivery import prepared
from za_native_station_profile_diff import HEX_SHA
from za_native_station_save_location_token import same_shape
from verify_violet_academy_party_persistence import prefixes


SAVE_FRAME = 7770
STAGE_SHA = '865093e9f09e2337c45357c06df683db1323dca6acbab914da8cfa639a8f6937'
STOCK_CONTROL_SHA = 'ebee01f44985a8a83e89e87e34eb077f8e7a9f3c1fa17a394b383e97114e07ff'
STOCK_RECEIPT_SHA = 'df392d65726c1350decc1ba1fb65c92b325311616a9de0715d932082124a1f04'
STOCK_FRAMES = ((ARRIVAL_FRAME, 'f7dcd71d74efeb3be91c85401701245ae0b8b2e6f64353e3f897a92fd24b61b8'),
                (SAVE_FRAME, '250a538c5988a562cc21e67a8c8ef94a6c3b801948e331a92d220232dd07cc46'))


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ('control', 'receipt', 'arrival-frame', 'save-frame', 'main'):
        parser.add_argument(f'--{name}-sha256', required=True)
    args = parser.parse_args()
    if any(not HEX_SHA.fullmatch(value) for value in vars(args).values()):
        raise ValueError('Expected exact pointers to the reviewed private replay and save')
    prior = released_report(FORWARD_JOB, FORWARD_REPORT_SHA)
    if prior['distinct_exact_known_2f_token'] is not True or prior['same_pinned_record_kind_and_width'] is not True:
        raise ValueError('Expected the existing stock 2F save witness')
    stock, stock_root = checked_pose_run(RUN, STOCK_CONTROL_SHA, STOCK_RECEIPT_SHA, STOCK_FRAMES)
    marked, root = checked_pose_run(EXIT_LABEL, args.control_sha256, args.receipt_sha256,
                                    ((ARRIVAL_FRAME, args.arrival_frame_sha256), (SAVE_FRAME, args.save_frame_sha256)),
                                    layer=EXIT_LABEL)
    if marked != stock | {'label': EXIT_LABEL, 'scene_identity_ingredient': EXIT_LABEL}:
        raise ValueError('The two native trials must differ only by the exact diagnostic layer')
    stage = released_report('paldea-unified-za-hotel-2f-exit-z-marker-stage-01', STAGE_SHA)
    ingredient, _, _ = prepared(EXIT_LABEL)
    if (ingredient != stage or stage['status'] != 'private_exit_marker_staged' or stage['logical_path'] != PATH
            or stage['original_sha256'] != EXACT_CHILD_SHA or stage['owner_index'] != 4 or stage['local_z_delta'] != 1.25):
        raise ValueError('Expected the exact released, single-lane diagnostic edit')
    readback = scoped_readback(root, [stage])
    if not readback['all_focused_full_native_ranges']:
        raise ValueError('The native game did not read the full staged ExitPoint owner')
    contract = launcher_contract()
    anchors = [reviewed_control(index, row) for index, row in enumerate(CONTROLS)]
    key = location_key(list(sealed_mains(anchors, expected_size=SAVE_SIZE)), contract)
    mains = tuple(sealed_mains(((stock_root / 'save/save_0/main', SOURCE_2F_MAIN_SHA),
                                (root / 'save/save_0/main', args.main_sha256)), expected_size=SAVE_SIZE))
    rows = [headers(raw, contract)[1].get(key) for raw in mains]
    if not all(map(same_shape, rows)):
        raise ValueError('The exact location block is missing from a completed native save')
    poses = [small_payload(raw, key, row, contract[0]) for raw, row in zip(mains, rows, strict=True)]
    if not all(pose.startswith(TARGET) for pose in poses):
        raise ValueError('Both private saves must land in the same exact stock 2F area')
    parties = [prefixes(raw, contract) for raw in mains]
    if len(parties[0]) != 6 or parties[0] != parties[1]:
        raise ValueError('The comparison requires the same six ordered party records')
    result = {'native_exact_mounted_read': readback, 'same_exact_stock_2f_location_token': True,
              'same_six_ordered_party_prefixes': True, 'same_private_main_bytes': mains[0] == mains[1],
              'changed_location_record_spans': record_changed_spans(*poses),
              **vector_summary(pose_f32_deltas(*poses)), 'observer_writes': 0}
    print(json.dumps(result, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
