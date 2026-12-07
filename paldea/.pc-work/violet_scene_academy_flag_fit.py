"""Isolate stock flag-cell order constraints while preserving every native shape key."""

from hashlib import sha256
import json
import re
from time import monotonic

from violet_scene_academy_ordered_fit import (
    DATA, DIAGONAL_SHA, DIGEST, FIT_SHA, OUTPUT as ORDERED_REPORT, _Budget, accepted_report,
    advance, fill_section, masks, plan_ordered, read_donor, read_exact_geometry,
)
from violet_scene_enrollment_attribution import bounded
from za_native_trace_packs import PRIVATE


ORDERED_SHA = '38870286b94d24da7dcb05dc9a0d94f9390e57492dfdbff0a9a933bed540b62f'
PACKING_SHA = '7a213a0dccb0cee06340319b9d9a28160dd6750a4d6f2c76bcff5752eafa4e77'
BEDROOM_RECIPE_SHA = '6f09a8fbf5dc2a29ff2068ce494f0a857387e8fb5a7037320706ededc247c12c'
BEDROOM_DELIVERY_SHA = 'ebdc202dc871df52264f324785b82eadd05c5a5659ac90bb71473585b3862ae8'
OUTPUT = 'violet-academy-ordered-flag-cells-feasibility-01.json'


def verified_bedroom_controls():
    qa = PRIVATE / 'unified-za-qa'
    recipe_raw, _ = bounded(qa / '_ingredients/violet-bedroom-full-collision-01/receipt.json', 4 * 1024)
    delivery_raw, _ = bounded(qa / 'hotel-bedroom-three-parts-01/bedroom-native-readback.json', 160 * 1024)
    if (sha256(recipe_raw).hexdigest(), sha256(delivery_raw).hexdigest()) != (BEDROOM_RECIPE_SHA, BEDROOM_DELIVERY_SHA):
        raise ValueError('academy_flag_zero_control_receipt_changed')
    recipe, delivery = json.loads(recipe_raw), json.loads(delivery_raw)
    if (recipe['material_and_flag_mapping_verified'] is not False or recipe['source_faces'] != 245
            or recipe['verified_partition_seams'] != 33 or delivery['run'] != 'hotel-bedroom-three-parts-01'
            or delivery['complete_native_read_ranges'] != 448 or delivery['verified_mounted_files'] != 448):
        raise ValueError('academy_flag_zero_control_scope_changed')
    for section in recipe['files']:
        matches = [entry for entry in delivery['files'] if entry['mounted_bytes_sha256'] == section['sha256']]
        if (section['verified_geometric_primitives'] != 128 or section['size'] != 6588 or len(matches) != 1
                or not matches[0]['logical_path'].endswith('.trcol')
                or matches[0]['expected_bytes'] != 6588 or matches[0]['native_read_coverage'] != 6588
                or matches[0]['complete_native_read_range'] is not True):
            raise ValueError('academy_flag_zero_control_live_reads_changed')
    if [row['source_section'] for row in recipe['files']] != [0, 1, 2]:
        raise ValueError('academy_flag_zero_control_section_ordinals_changed')


def validate_flag_extents(allocation, slots):
    rows = allocation['sections']
    if (len(rows) != 25 or len(slots) != 25 or allocation['sha256'] != DIGEST
            or allocation['section_arrays_referenced_multiple_times'] != []):
        raise ValueError('academy_flag_stock_allocation_scope_changed')
    ids, widths = set(), []
    for section, slot in zip(rows, slots):
        row = section['typed_arrays']['flag_bytes']
        n = (slot['faces'] + 3) // 4
        if (section['ordinal'] != slot['section'] or section['declared_primitive_capacity'] != slot['faces']
                or section['uniquely_verified_vertex_capacity'] != slot['vertices'] or row['item'] in ids
                or row['type_name'] != 'hkUint8' or row['record_width_bytes'] != 1
                or (row['count'], row['declared_bytes'], section['flag_bytes_required_at_two_bits_per_primitive']) != (n, n, n)
                or not row['bytes_after_declared_all_zero'] or section['flag_declared_minus_required']):
            raise ValueError('academy_flag_stock_item_is_not_exact_independent_cells')
        ids.add(row['item'])
        widths.append(n)
    if (slots[0]['faces'], slots[0]['vertices'], len(slots[0]['quad_slots']), slots[0]['triangle_slots'],
            slots[0]['odd_key_slots'], widths[0]) != (66, 111, 19, [], [], 17):
        raise ValueError('academy_flag_first_section_signature_changed')
    return widths


def stock_blocker(faces, first):
    allowed, states = masks(first), 1
    for ordinal, _, mode in faces[:first['faces']]:
        following = advance(states, allowed[mode])
        if not following:
            return {'source_primitive': ordinal, 'source_mode': mode,
                    'next_native_slot_ordinals': [i for i in range(first['faces']) if (states >> i) & 1]}
        states = following
    raise ValueError('academy_flag_exact_stock_order_blocker_not_reproduced')


def neutralize_reservations(slots, sections):
    return [dict(row, quad_slots=row['odd_key_slots'], triangle_slots=[]) if row['section'] in sections else row for row in slots]


def probe(faces, quantized, slots, widths, budget):
    attempts = []
    first_blocker = stock_blocker(faces, slots[0])
    if not first_blocker['next_native_slot_ordinals']:
        raise ValueError('academy_flag_stock_blocker_has_no_native_slot_witness')
    for sections in ([0], [row['section'] for row in slots]):
        candidate = neutralize_reservations(slots, sections)
        first, rejected = fill_section(faces, quantized, candidate[0], (0,), budget)
        if first:
            assignment, blocker = plan_ordered(faces, quantized, candidate, budget)
        else:
            assignment = None
            blocker = {'first_unreachable_native_section': 0, 'refused_transitions': dict(rejected)}
        attempts.append({'hypothetical_neutral_flag_sections': sections, 'hypothetical_neutral_flag_bytes': sum(widths[i] for i in sections),
                         'native_section_zero_ordered_source_prefixes': sorted(first), 'exact_ordered_fit': assignment is not None,
                         'first_full_partition_blocker': blocker})
        if assignment or not first:
            return first_blocker, attempts, assignment
    return first_blocker, attempts, None


def main():
    fit = accepted_report('violet-academy-fixed-layout-feasibility-01.json', FIT_SHA)
    diagonal = accepted_report('violet-academy-primitive-1002-01.json', DIAGONAL_SHA)
    ordered = accepted_report(ORDERED_REPORT, ORDERED_SHA)
    allocation = accepted_report('za-hotel-collision-item-packing-02.json', PACKING_SHA, cap=96 * 1024)
    verified_bedroom_controls()
    slots = fit['native_sections']
    widths = validate_flag_extents(allocation, slots)
    donor = read_exact_geometry(lambda data, items, layout, budget: read_donor(data, items, layout, budget, diagonal))
    faces, quantized = donor.pop('_faces'), donor.pop('_quantized')
    if (len(faces) != 1232 or donor != ordered['donor'] or donor['grid_failures']
            or ordered['exact_ordered_native_slot_fit'] is not False
            or ordered['first_partition_blocker']['refused_transitions'] != {'reserved_native_slot_order': 1}):
        raise ValueError('academy_flag_ordered_donor_or_first_blocker_changed')
    budget = _Budget()
    budget.deadline = monotonic() + 12
    first, attempts, assignment = probe(faces, quantized, slots, widths, budget)
    report = {'kind': 'violet_academy_ordered_neutral_flag_feasibility', 'prior_ordered_report_sha256': ORDERED_SHA,
              'stock_hotel_item_packing_sha256': PACKING_SHA, 'bedroom_stage_receipt_sha256': BEDROOM_RECIPE_SHA,
              'bedroom_completed_native_byte_read_report_sha256': BEDROOM_DELIVERY_SHA,
              'stock_shape_tag_table_sha256_unchanged_by_hypothesis': fit['native_shape_tag_bytes_sha256'],
              'source': donor['source'], 'source_faces': len(faces), 'first_exact_stock_order_blocker': first,
              'attempts': attempts, 'ordered_assignment': assignment, 'game_payload_written': False,
              'native_shape_tag_keys_remapped': False, 'flag_semantics_or_material_equivalence_verified': False,
              'multi_section_neutral_flag_native_behavior_verified': False}
    with (DATA / OUTPUT).open('x', encoding='utf-8') as out:
        json.dump(report, out, separators=(',', ':'), allow_nan=False)
        out.write('\n')
    print(json.dumps({'source_faces': len(faces), 'first_stock_blocker': first, 'attempts': attempts}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'academy_flag_fit_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
