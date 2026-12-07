"""Check wire compatibility for the sealed four-field wildcard parameter pair."""

from itertools import combinations

from violet_mother_motion_slot import nonoverlapping, table_blocks
from violet_scene_bedroom_mother_actor import ASSET
from violet_scene_dependencies import _Reader
from za_native_hotel_pose import storage_widths
from za_native_wild_entry_member import table_shape


CHILD_SHAPE = {'inline_bytes': 20, 'present_slots': [0, 1, 2, 3]}
PAIRED_OPTIONS = [
    {'candidate_shape': 'string_shape', 'child_table_count': 0, 'first_child_shape_metadata': []},
    {'candidate_shape': 'vector_of_child_tables_shape', 'child_table_count': 1,
     'first_child_shape_metadata': [CHILD_SHAPE]},
]
MAX_STRING, MAX_CHILD_VECTOR = 160, 4


def require_exact_pair(previous, replay):
    view = previous['shape_comparison']
    if (replay != previous or len(previous['members']) != 2 or view['same_root_envelope'] is not True
            or view['slot_zero_statuses'] != ['ambiguous_target_shape_withheld'] * 2
            or view['slot_zero_matching_structural_options'] != PAIRED_OPTIONS
            or view['unique_interpretation_verified'] is not False or view['independent_schema_verified'] is not False
            or previous['native_spawn_receiver_verified'] is not False):
        raise ValueError('The complete sealed member pair or its two wire alternatives changed')


def string_candidate(reader, target, protected, exact_resource):
    try:
        count = reader.unpack('I', target)
        if not 0 <= count <= MAX_STRING:
            return None
        spans = [('string_candidate', target, target + 5 + count)]
        reader.check(target, 5 + count)
        if not nonoverlapping([*protected, *spans]):
            return None
        raw = reader.raw_string(target)
        if len(raw) != count or reader.unpack('B', target + 4 + count) != 0:
            return None
        text = raw.decode('utf-8', 'strict')
    except (ValueError, UnicodeError):
        reader.budget.check()
        return None
    return {'printable': text.isprintable() and bool(text), 'matches_trinity_resource_grammar': bool(ASSET.fullmatch(text)),
            'matches_independent_exact_model_resource': raw == exact_resource}, spans


def field_options(child, slot, protected, exact_resource):
    reader = child.reader
    try:
        addr = child.field(slot, 4, required=True)
        target = child.pointer(slot, required=True)
        if addr % 4 or target % 4 or target < child.at + child.byte_size:
            return {}
        reader.check(target, 4)
    except ValueError:
        reader.budget.check()
        return {}
    options = {}
    text = string_candidate(reader, target, protected, exact_resource)
    if text is not None:
        options['string'] = text
    try:
        table = reader.table(target)
        spans = table_blocks(table)
        if len(table.slots) <= 12 and nonoverlapping([*protected, *spans]):
            options['table'] = table_shape(table), spans
    except ValueError:
        reader.budget.check()
    try:
        count = reader.unpack('I', target)
        if 0 < count <= MAX_CHILD_VECTOR:
            end = target + 4 * (count + 1)
            offsets = child.vector(slot, MAX_CHILD_VECTOR, required=True)
            if len(offsets) == len(set(offsets)) == count and all(at >= end for at in offsets):
                tables = [reader.table(at) for at in offsets]
                spans = [('vector_directory', target, end), *(span for table in tables for span in table_blocks(table))]
                if all(len(table.slots) <= 12 for table in tables) and nonoverlapping([*protected, *spans]):
                    options['table_vector'] = [table_shape(table) for table in tables], spans
    except ValueError:
        reader.budget.check()
    return options


def wire_observation(payload, budget, exact_resource, *, keep_slot2=None):
    reader = _Reader(memoryview(payload), budget)
    root = reader.root
    if table_shape(root) != {'inline_bytes': 8, 'present_slots': [0]} or storage_widths(root) != {0: 4}:
        raise ValueError('The exact root slot storage shape changed')
    protected = [('root_offset', 0, 4), *table_blocks(root)]
    vector = root.pointer(0, required=True)
    (child_at,) = root.vector(0, 1, required=True)
    child = reader.table(child_at)
    string = string_candidate(reader, vector, protected, exact_resource)
    protected.extend([('single_vector_directory', vector, vector + 8), *table_blocks(child)])
    if (vector < root.at + root.byte_size or child_at < vector + 8 or string is None
            or table_shape(child) != CHILD_SHAPE or storage_widths(child) != dict.fromkeys(range(4), 4)
            or not nonoverlapping(protected)):
        raise ValueError('The sealed vector branch or its separated 20-byte child does not reproduce')
    options = [field_options(child, slot, protected, exact_resource) for slot in range(4)]
    if keep_slot2 is not None:
        option = options[2].get('table')
        if option is None:
            raise ValueError('The selected slot-2 table no longer has the admitted direct shape')
        target, spans = option
        table = reader.table(child.pointer(2, required=True))
        if table_shape(table) != target or table_blocks(table) != spans:
            raise ValueError('The same exact direct slot-2 table did not reproduce')
        keep_slot2((table, [*protected, *spans]))
    return string[0], options


def compare_wire(payloads, budget, exact_resource, *, keep_slot2=None):
    root_strings, members = zip(*(wire_observation(raw, budget, exact_resource, keep_slot2=keep_slot2)
                                  for raw in payloads), strict=True)
    slots, conflicts = [], []
    common = []
    for key, (first, second) in enumerate(zip(*members, strict=True)):
        roles = sorted(role for role in first.keys() & second.keys()
                       if role == 'string' or first[role][0] == second[role][0])
        common.append(roles)
        row = {'slot': key, 'four_byte_storage_in_both': True, 'compatible_pointer_shapes_in_both': roles}
        if 'string' in first or 'string' in second:
            row['string_candidate_checks_in_pair_order'] = [
                dict(entry['string'][0], validated_string_candidate=True) if 'string' in entry
                else {'validated_string_candidate': False} for entry in (first, second)]
        slots.append(row)
    for i, j in combinations(range(4), 2):
        if any(not nonoverlapping([*entry[i][a][1], *entry[j][b][1]])
               for entry in members for a in common[i] for b in common[j]):
            conflicts.append([i, j])
    return {'status': 'same_bounded_vector_wire_shape_field_semantics_withheld',
            'root_vector_child_storage_ranges_disjoint_in_both': True, 'root_slot_string_checks_in_pair_order': root_strings,
            'child_field_wire_checks': slots, 'slot_pairs_with_possible_target_range_overlap': conflicts,
            'root_slot_interpretation_resolved': False, 'typed_field_or_reference_roles_verified': False,
            'placement_or_spawn_registration_verified': False}
