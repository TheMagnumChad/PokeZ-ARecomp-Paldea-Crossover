"""Classify the sealed motion root's slot 0 with one immediate table layer."""

from hashlib import sha256
import json
import re
from time import monotonic

from violet_mother_message_table import DATA, IMAGE, TRACE_SHA, accepted_trace, source_stamp
from violet_mother_model_paths import verified_json
from violet_mother_motion_root import DESCRIPTOR, MOTION_OWNER, OBSERVED, verify_owner_reads
from violet_scene_academy_render_closure import exact_encoded_sha
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv
from violet_scene_render_compare import root_signature
from violet_scene_room_family import read_member
from za_native_hotel_pose import storage_widths
from za_native_station_asset_identity import member_coverage


ROOT_REPORT_SHA = 'a3be911f1b7cb32529e15463eda65e8e8129d31e9e265440e0d9189045c11058'
PAYLOAD_SHA = '97584bed5898c36c1ece0adb42ff69e63e0304114452874b622325f8c5ce66f4'
KEY = 0xa9a725c3ac5409fa
WIDTH = 64
SHAPE = {'declared_slots': 1, 'present_slots': [0], 'inline_bytes': 8}
NAME = re.compile(r'(?:\.\./){0,8}[A-Za-z0-9_][A-Za-z0-9_./:@+-]{0,62}')


def accepted_descriptor():
    proof = verified_json('violet-native-mother-motion-root-01.json', ROOT_REPORT_SHA)
    row = proof['descriptor']
    member = {'pack': MOTION_OWNER, 'member_hash': f'{KEY:016x}', 'encoded_bytes': WIDTH,
              'decoded_size_declared': WIDTH, 'encoding': 'stored', 'decoded_sha256': PAYLOAD_SHA}
    if (proof['kind'] != 'violet_mother_motion_root_preflight' or proof['source_unchanged'] is not True
            or proof['native_kitchen_trace_sha256'] != TRACE_SHA or proof['decoded_members'] != 1
            or row['status'] != 'one_exact_motion_descriptor_decoded' or row['logical_path_candidate'] != DESCRIPTOR
            or row['catalogue_owners'] != [MOTION_OWNER] or row['member_hash'] != member['member_hash'] or row['member'] != member
            or row['encoded_sha256'] != PAYLOAD_SHA or row['observed_shape']['root'] != SHAPE
            or row['observed_shape']['direct_path_pointers'] or fnv(DESCRIPTOR) != KEY):
        raise ValueError('mother_motion_slot_pinned_descriptor_identity_changed')
    return row, proof['full_original_kitchen_owner_reads']


def table_blocks(table):
    reader = table.reader
    at = table.at
    vtable = at - reader.unpack('i', at)
    width = reader.unpack('H', vtable)
    return [('table', at, at + table.byte_size), ('vtable', vtable, vtable + width)]


def nonoverlapping(blocks):
    return all(not (start < other_end and other_start < stop) or
               kind == other_kind == 'vtable' and (start, stop) == (other_start, other_end)
               for i, (kind, start, stop) in enumerate(blocks)
               for other_kind, other_start, other_end in blocks[:i])


def string_shape(reader, at, protected):
    try:
        count = reader.unpack('I', at)
        reader.check(at + 4, count + 1)
        if not nonoverlapping([*protected, ('string', at, at + 5 + count)]):
            return None
        if not count:
            return {'string_bytes': 0, 'printable_utf8': True} if reader.data[at + 4] == 0 else None
        text = reader.raw_string(at).decode('utf-8', 'strict')
    except (UnicodeError, ValueError):
        reader.budget.check()
        return None
    result = {'string_bytes': count, 'printable_utf8': text.isprintable()}
    if NAME.fullmatch(text):
        result['exact_label_or_path'] = text
    return result


def immediate_table(table, protected):
    reader = table.reader
    body, vtable = table_blocks(table)
    fields = []
    for slot, width in sorted(storage_widths(table).items()):
        field = {'slot': slot, 'table_relative_offset': table.slots[slot], 'field_storage_extent_bytes': width}
        fields.append(field)
        if width != 4:
            continue
        at = table.field(slot, 4, required=True)
        if at % 4:
            continue
        field['u32_storage_word'] = reader.unpack('I', at)
        try:
            target = table.pointer(slot, required=True)
        except ValueError:
            reader.budget.check()
            continue
        if target >= body[2]:
            field['in_bounds_forward_target_offset'] = target
            string = string_shape(reader, target, protected)
            if string is not None:
                field['validated_direct_string_shape'] = string
    return {'table_offset': table.at, 'vtable_offset': vtable[1], 'vtable_bytes': vtable[2] - vtable[1],
            'table_shape': root_signature(table), 'immediate_fields': fields}


def slot_topology(payload, budget):
    if len(payload) != WIDTH:
        raise ValueError('mother_motion_slot_exact_payload_width_changed')
    reader = _Reader(memoryview(payload), budget)
    root = reader.root
    if root_signature(root) != SHAPE or storage_widths(root) != {0: 4}:
        raise ValueError('mother_motion_slot_exact_root_shape_changed')
    slots = [('root_offset', 0, 4), *table_blocks(root)]
    if not nonoverlapping(slots):
        raise ValueError('mother_motion_slot_root_blocks_overlap')
    at = root.field(0, 4, required=True)
    witness = {'field_offset': at, 'u32_storage_word': reader.unpack('I', at), 'matched_target_shapes': []}
    try:
        target = root.pointer(0, required=True)
    except ValueError:
        budget.check()
        return dict(witness, classification='no_valid_forward_target')
    if target < root.at + root.byte_size or not nonoverlapping([*slots, ('pointer_target', target, target + 4)]):
        return dict(witness, classification='no_disjoint_forward_target')
    witness['forward_target_offset'] = target
    compatible = witness['matched_target_shapes']
    string = string_shape(reader, target, slots)
    if string is not None:
        compatible.append({'kind': 'direct_string', **string})
    try:
        child = reader.table(target)
        protected = [*slots, *table_blocks(child)]
        if nonoverlapping(protected):
            compatible.append({'kind': 'direct_table', 'child': immediate_table(child, protected)})
    except ValueError:
        budget.check()

    count = reader.unpack('I', target)
    try:
        if 0 < count <= 8:
            targets = root.vector(0, 8, required=True)
            stop = target + 4 * (count + 1)
            if len(set(targets)) == count and all(child >= stop for child in targets):
                tables = tuple(reader.table(child) for child in targets)
                protected = [*slots, ('vector_directory', target, stop)]
                for table in tables:
                    protected.extend(table_blocks(table))
                if nonoverlapping(protected):
                    compatible.append({'kind': 'vector_of_tables', 'element_count': count,
                                       'children': [immediate_table(table, protected) for table in tables]})
        elif count == 0:
            compatible.append({'kind': 'empty_vector_element_type_unresolved', 'element_count': 0})
    except ValueError:
        budget.check()
    witness['classification'] = (compatible[0]['kind'] if len(compatible) == 1 else
                                 'ambiguous_structural_targets' if compatible else 'no_supported_target_shape')
    return witness


def main():
    descriptor, owner_proof = accepted_descriptor()
    trace = accepted_trace()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 14
    if archive_members(IMAGE, before[0], {KEY}, budget)[KEY] != [MOTION_OWNER]:
        raise ValueError('mother_motion_slot_current_owner_changed')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if verify_owner_reads(archive, trace) != owner_proof:
            raise ValueError('mother_motion_slot_original_kitchen_reads_changed')
        start, width, ordinal, millis = OBSERVED[MOTION_OWNER]
        archive.read_pack(MOTION_OWNER, maximum_width=width)
        coverage = member_coverage(archive, MOTION_OWNER, DESCRIPTOR, [(ordinal, start, start + width, millis)])
        if coverage != descriptor['native_complete_encoded_coverage'] or exact_encoded_sha(
                archive, MOTION_OWNER, DESCRIPTOR, descriptor['member']) != PAYLOAD_SHA:
            raise ValueError('mother_motion_slot_native_range_or_encoded_hash_changed')
        member, payload, reason = read_member(archive, MOTION_OWNER, KEY, WIDTH)
        if reason or member != descriptor['member'] or len(payload) != WIDTH or sha256(payload).hexdigest() != PAYLOAD_SHA:
            raise ValueError('mother_motion_slot_same_stored_descriptor_decode_refused')
        shape = slot_topology(payload, budget)
        if set(archive.opened) != {MOTION_OWNER} or archive.total_read != width:
            raise ValueError('mother_motion_slot_unexpected_owner_read')
    if source_stamp(IMAGE) != before:
        raise ValueError('mother_motion_slot_source_changed')
    report = {'kind': 'violet_mother_motion_slot_topology', 'accepted_motion_root_receipt_sha256': ROOT_REPORT_SHA,
              'native_kitchen_trace_sha256': TRACE_SHA, 'logical_path': DESCRIPTOR, 'member': member,
              'root_slot_0': shape, 'source_unchanged': True, 'decoded_members': 1, 'asset_dependency_lookups': 0,
              'motion_field_semantics_verified': False, 'native_scheduler_binding_verified': False,
              'native_played_pose_verified': False}
    with (DATA / 'violet-native-mother-motion-slot-01.json').open('x', encoding='utf-8') as out:
        json.dump(report, out, indent=2)
        out.write('\n')
    print(json.dumps({'slot_0_classification': shape['classification'], 'decoded_members': 1,
                      'dependency_lookups': 0}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'mother_motion_slot_topology_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
