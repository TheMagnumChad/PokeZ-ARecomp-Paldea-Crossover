"""Compare only independently admitted direct resource literals in the sealed slot-2 table."""

from violet_mother_motion_slot import nonoverlapping
from za_native_hotel_pose import storage_widths
from za_native_lechonk_catalogue import QUERIES, STOCK_MOTION, model_folder
from za_native_lechonk_personal import CATALOGUE_SHA


STOCK_CATALOGUE_JOB = 'paldea-unified-za-lechonk-catalogue-01'


def require_wire_report(prior, replay, pair_sha):
    wire = prior['wire_comparison']
    slots = wire['child_field_wire_checks']
    if (prior != replay or prior['prior_pair_report_sha256'] != pair_sha or prior['only_two_singletons_decoded'] is not True
            or prior['native_spawn_receiver_verified'] is not False or len(prior['members']) != 2
            or wire['root_vector_child_storage_ranges_disjoint_in_both'] is not True
            or wire['typed_field_or_reference_roles_verified'] is not False
            or wire['placement_or_spawn_registration_verified'] is not False
            or [row['slot'] for row in slots] != [0, 1, 2, 3]
            or [row['slot'] for row in slots if 'table' in row['compatible_pointer_shapes_in_both']] != [2]
            or any(any(row.values()) for row in wire['root_slot_string_checks_in_pair_order'])):
        raise ValueError('The complete sealed wire report or its sole jointly supported slot-2 table changed')


def resource_witnesses(released_report, delivery, known_model):
    if known_model != (model_folder('0753') + '.trmdl').encode('ascii'):
        raise ValueError('The independently verified Fletchling model literal changed')
    known = {'stock_fletchling_model': known_model}
    # Admit the older exact canonical motion only when it is also the current adjacent peer owner.
    if delivery['identical_four_request_group_both_runs'][1]['whole_named_owner'] == STOCK_MOTION:
        report = released_report(STOCK_CATALOGUE_JOB, CATALOGUE_SHA)
        path = QUERIES['stock_base_motion_control']
        if (report['exact_paths']['stock_base_motion_control'] !=
                {'queried_path': path, 'directory_rows': 1, 'unique_indexed_owner': STOCK_MOTION}
                or STOCK_MOTION not in {row['pack'] for row in report['verified_full_stock_control_reads']}
                or report['pack_payloads_read'] != 0):
            raise ValueError('The exact independently verified adjacent motion literal changed')
        known['stock_neighbor_base_motion'] = path.encode('ascii')
    return known


def direct_stock_refs(table, protected, known):
    if len(table.slots) > 12 or not nonoverlapping(protected):
        raise ValueError('The admitted direct table is outside its protected bounds')
    reader, matches = table.reader, {role: [] for role in known}
    for slot, width in storage_widths(table).items():
        if width != 4:
            continue
        try:
            addr = table.field(slot, 4, required=True)
            target = table.pointer(slot, required=True)
            if addr % 4 or target % 4 or target < table.at + table.byte_size:
                continue
            count = reader.unpack('I', target)
            for role, literal in known.items():
                if count != len(literal):
                    continue
                end = target + 5 + count
                reader.check(target, 5 + count)
                if (nonoverlapping([*protected, ('exact_literal', target, end)])
                        and reader.unpack('B', end - 1) == 0 and reader.raw_string(target) == literal):
                    matches[role].append(slot)
        except ValueError:
            reader.budget.check()
    return matches


def compare_slot2(captures, known):
    if len(captures) != 2:
        raise ValueError('Expected two exact slot-2 table captures')
    matches = [direct_stock_refs(table, protected, known) for table, protected in captures]
    any_match = any(fields for member in matches for fields in member.values())
    return {'status': 'exact_stock_resource_literal_witness' if any_match else 'no_exact_grounded_resource_literal',
            'direct_matching_slots_by_known_resource_in_pair_order': matches,
            'park_slot2_semantics_without_new_evidence': not any_match,
            'stock_configuration_or_placement_field_semantics_verified': False,
            'nested_tables_followed': 0}
