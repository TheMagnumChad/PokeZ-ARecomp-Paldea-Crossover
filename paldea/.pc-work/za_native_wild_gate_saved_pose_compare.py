"""Compare the one verified pose record in the sealed South Boulevard walk and Continue."""

import json

from za_native_hotel_save_location_token import CONTROLS, headers, launcher_contract, reviewed_control, small_payload
from za_native_hotel_saved_pose_compare import (
    SAVE_SIZE, WIDTH, checked_pose_run, location_key, pose_f32_deltas, record_changed_spans, sealed_mains,
    vector_summary,
)
from za_native_station_save_location_token import STATION, prerequisites, same_shape


SOURCE = 'stock-wild-target-01'
SOURCE_RELOAD = 'stock-wild-continue-01'
DESTINATION = 'stock-wild-gate-forward-save-01'
DESTINATION_RELOAD = 'stock-wild-gate-forward-load-01'
SOURCE_MAIN = 'bd098bc06c631ec5f34f234e85effa2ef38df54ff214048da95c91c39701d6fc'
DESTINATION_MAIN = '404f1b81379043baff44e931cc568f68c42cc84dfb0fadc61fff7723d222d75a'
PREFIX_BYTES = len(STATION)  # Only the length of the previously witnessed prefix is used here.


def sealed_pair():
    source, source_run = checked_pose_run(
        SOURCE, 'c37d8842574ef215ca83001401a5a06f9386531d28a984fc21f19177434aa93a',
        '567e1217cdb62d8df43133a04617d9b625fd0febb3c8408c5e0c8487d4c27fc3', ())
    source_reload, source_reload_run = checked_pose_run(
        SOURCE_RELOAD, '123372d096ebed1d5d5cfd2674998cfa7dcf123c419e18c77504acebce6a196b',
        'e28014c6e42622f5d3c8bf808c263aad7f901061844242513bb78f2fbd6fa284', ())
    destination, destination_run = checked_pose_run(
        DESTINATION, '84e1a384a9285893968464473c7dac390faff4ba1f0a916e4128f4dd3922ad97',
        '7c795a50bb025755432634bc40d13902ff6e1f60c0f8f620c679799e76c58f73', (
            (2090, '9d6edb86a5b2fe5988155300a5d460a7f975f57bb2232803ac624290aeec6cba'),
            (2440, 'fe1fc80a2b09a497e084c86ff529f6eec6916ac8345f457998415558d392be54'),
            (3900, '9d3b36571066cb9f87935a42413a2bd55da779c19cf23673215bfb1855754e84'),
        ))
    destination_reload, destination_reload_run = checked_pose_run(
        DESTINATION_RELOAD, 'b4d8286b99cb3d487f4c2b6d45bda3e5f81db23a7e63facf75d20113fd7b7456',
        '80f22e7b4528634242cdfc5ac8d6ee5f6532e8197db47c46a1093a44039e41ad', (
            (1940, 'ff83eac037595b40035180f5556adfca4ebfd4ed2fa843f264ec92b82fdda191'),
        ))
    if (source['supplied_save_seed'] != 'lumiose-open-01' or source_reload['qa_save_seed'] != SOURCE
            or destination['qa_save_seed'] != SOURCE or destination_reload['qa_save_seed'] != DESTINATION
            or destination['input'] != '900:A:10,2200:STICK_UP:100,2710:X:10,3060:R:10,3450:A:10'
            or destination_reload['input'] != '900:A:10'):
        raise ValueError('Expected the sealed stock gate approach, Save and independent Continue')
    mains = [(run / 'save/save_0/main', sha) for run, sha in (
        (source_run, SOURCE_MAIN), (destination_run, DESTINATION_MAIN),
        (source_reload_run, SOURCE_MAIN), (destination_reload_run, DESTINATION_MAIN),
    )]
    before, after, _, _ = sealed_mains(mains, expected_size=SAVE_SIZE)
    return before, after


def compare(before, after):
    spans = record_changed_spans(before, after)
    same_prefix = before[:PREFIX_BYTES] == after[:PREFIX_BYTES]
    result = {'record_bytes_compared_per_save': WIDTH, 'region_prefix_bytes_compared': PREFIX_BYTES,
              'region_prefix_equal': same_prefix, 'changed_spans': spans}
    if same_prefix:
        return result | vector_summary(pose_f32_deltas(before, after))
    return result | dict(paired_delta_length_36_40=None, separate_delta_magnitude_52=None, axis_or_units_verified=False)


def main():
    mains = sealed_pair()
    prerequisites()
    contract = launcher_contract()
    # Reauthenticate the existing Hotel/station witness. Select no candidates from the outdoor saves.
    controls = [reviewed_control(i, case) for i, case in enumerate(CONTROLS)]
    key = location_key(list(sealed_mains(controls)), contract)
    rows = [headers(raw, contract)[1].get(key) for raw in mains]
    if not all(map(same_shape, rows)):
        raise ValueError('The previously verified pose record is missing or has a different width')
    selected = [small_payload(raw, key, row, contract[0]) for raw, row in zip(mains, rows, strict=True)]
    print(json.dumps(compare(*selected), allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
