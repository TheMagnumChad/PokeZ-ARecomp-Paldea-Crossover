"""Compare the sealed stock movements and doorway contrast in Hotel Z saves."""

from argparse import ArgumentParser
import json

from za_native_hotel_save_location_token import CONTROLS, headers, launcher_contract, reviewed_control, small_payload
from za_native_hotel_saved_pose_compare import (
    SAVE_SIZE, WIDTH, changed_spans, check_moved_reload, checked_pair, encrypted_hotel_prefix, released_report,
    sealed_mains, selected_f32_deltas, vector_summary,
)
from za_native_station_profile_diff import WORK, load_control
from za_native_station_save_location_token import prerequisites


MOTION_JOB = 'paldea-unified-za-hotel-stock-motion-vector-01'
MOTION_SHA = '42a5d539f5d850d14a80448e133bdf413e8642d82c8a43f9e20047eb82bb514d'
CIPHER_JOB = 'paldea-unified-za-hotel-ciphertext-movement-01'
CIPHER_SHA = '699b0854965a791c0171e046db677d6df9aefff063e359ca839aa1670ba31bc5'
MIN_WIDTH, MAX_WIDTH, MAX_RECORDS = 12, 128, 93
MAX_CIPHER_BYTES = MAX_WIDTH * MAX_RECORDS
ARRIVAL, FORWARD, LEFT = (0, 1), (0, 2), (2, 3)
IGNORED_HOTEL_BYTES = range(36, 44)
COUNT_FIELDS = (
    'unchanged_shape_records', 'compared_ciphertext_bytes_per_main', 'records_changed_in_doorway',
    'records_changed_in_forward', 'records_changed_in_left', 'records_changed_in_both_stock_moves',
    'records_with_shared_stock_cells', 'shared_stock_cells',
    'records_with_shared_stock_cells_unchanged_in_doorway', 'shared_stock_cells_unchanged_in_doorway',
    'hotel_records_with_shared_stock_cells', 'other_records_with_shared_stock_cells',
)


def checked_inputs():
    released_report(MOTION_JOB, MOTION_SHA)
    inputs = checked_pair()
    check_moved_reload()
    prerequisites()
    forward_name = CONTROLS[1][0]
    forward, _ = load_control(WORK / f'unified-za-{forward_name}.json')
    z3, _ = load_control(WORK / 'unified-za-hotel-z3-arrival-save-01.json')
    steps = forward['input'].split(',')
    step = '4050:STICK_UP:48'
    if (forward['supplied_save_seed'] != z3['supplied_save_seed'] or steps.count(step) != 1
            or [part for part in steps if part != step] != z3['input'].split(',')):
        raise ValueError('The stock forward control must add only the sealed ordinary movement input')
    inputs.extend(reviewed_control(index, CONTROLS[index]) for index in (1, 2))
    return inputs


def eligible_rows(raw, contract):
    rows = {key: row for key, row in headers(raw, contract)[1].items()
            if row.kind == 4 and MIN_WIDTH <= row.width <= MAX_WIDTH}
    if len(rows) > MAX_RECORDS or sum(row.width for row in rows.values()) > MAX_CIPHER_BYTES:
        raise ValueError('The exact small-record ciphertext budget was exceeded')
    if any(row.subtype is not None or row.stream_offset != 5 for row in rows.values()):
        raise ValueError('A kind-4 record does not start at the known cipher stream phase')
    return rows


def changed_cells(before, after, left, right, pad, skipped):
    changed, cells = False, set()
    full_words = left.width - left.width % 4
    for i in range(left.width):
        if i in skipped:
            continue
        a, b = left.offset + i, right.offset + i
        # The shared per-key stream cancels. Compare against the outer pad difference.
        if (before[a] ^ after[b]) != (pad[a % len(pad)] ^ pad[b % len(pad)]):
            changed = True
            if i < full_words:
                cells.add(i // 4)
    return changed, cells


def matched_hotel(mains, contract):
    layouts = [eligible_rows(raw, contract) for raw in mains]
    first = layouts[0]
    if any(layout.keys() != first.keys() or any(row.width != first[key].width for key, row in layout.items())
           for layout in layouts[1:]):
        raise ValueError('An eligible kind-4 record or width changed between the sealed cases')
    pad = contract[0]
    hotel = [key for key, row in first.items() if row.width == WIDTH
             and all(encrypted_hotel_prefix(raw, key, layout[key], pad)
                     for raw, layout in zip(mains, layouts, strict=True))]
    if len(hotel) != 1:
        raise ValueError('The known Hotel record is absent or ambiguous')
    hotel_key, = hotel
    return layouts, hotel_key


def summarize(mains, contract):
    if len(mains) != 4:
        raise ValueError('Expected the four independently sealed Hotel mains')
    layouts, hotel_key = matched_hotel(mains, contract)
    first, pad = layouts[0], contract[0]
    counts = dict.fromkeys(COUNT_FIELDS, 0)
    counts['unchanged_shape_records'] = len(first)
    counts['compared_ciphertext_bytes_per_main'] = sum(row.width for row in first.values()) - len(IGNORED_HOTEL_BYTES)
    for key in first:
        rows = [layout[key] for layout in layouts]
        skipped = IGNORED_HOTEL_BYTES if key == hotel_key else ()
        arrival, forward, left = (changed_cells(mains[a], mains[b], rows[a], rows[b], pad, skipped)
                                  for a, b in (ARRIVAL, FORWARD, LEFT))
        shared = forward[1] & left[1]
        stock_only = shared - arrival[1]
        counts['records_changed_in_doorway'] += arrival[0]
        counts['records_changed_in_forward'] += forward[0]
        counts['records_changed_in_left'] += left[0]
        counts['records_changed_in_both_stock_moves'] += forward[0] and left[0]
        counts['records_with_shared_stock_cells'] += bool(shared)
        counts['shared_stock_cells'] += len(shared)
        counts['records_with_shared_stock_cells_unchanged_in_doorway'] += bool(stock_only)
        counts['shared_stock_cells_unchanged_in_doorway'] += len(stock_only)
        if shared:
            field = 'hotel_records_with_shared_stock_cells' if key == hotel_key else 'other_records_with_shared_stock_cells'
            counts[field] += 1
    return counts


def forward_vector(mains, contract, prior):
    if len(mains) != 2:
        raise ValueError('Expected only the sealed stock Z3 and forward mains')
    layouts, key = matched_hotel(mains, contract)
    first = layouts[0]
    if (len(first) != prior['unchanged_shape_records']
            or sum(row.width for row in first.values()) - len(IGNORED_HOTEL_BYTES) != prior['compared_ciphertext_bytes_per_main']
            or prior['records_changed_in_forward'] != 1 or prior['hotel_records_with_shared_stock_cells'] != 1
            or prior['other_records_with_shared_stock_cells'] != 0):
        raise ValueError('Expected the exact prior stock movement comparison and singleton Hotel record')
    before, after = (small_payload(raw, key, layout[key], contract[0])
                     for raw, layout in zip(mains, layouts, strict=True))
    return dict(vector_summary(selected_f32_deltas(before, after)), changed_spans=changed_spans(before, after))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--forward-vector', action='store_true')
    args = parser.parse_args()
    prior = released_report(CIPHER_JOB, CIPHER_SHA) if args.forward_vector else None
    inputs = checked_inputs()
    if args.forward_vector:
        inputs = [inputs[index] for index in FORWARD]
    mains = list(sealed_mains(inputs))
    stationary_count = 1 if args.forward_vector else 2
    if any(len(raw) != SAVE_SIZE for raw in mains[:stationary_count]):
        raise ValueError('The exact stationary save extent changed')
    contract = launcher_contract()
    result = forward_vector(mains, contract, prior) if args.forward_vector else summarize(mains, contract)
    print(json.dumps(result, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
