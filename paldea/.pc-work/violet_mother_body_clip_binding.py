"""Find rooted motion-member references inside Mother's one observed base-motion pack."""

from collections import Counter
import json
from pathlib import PurePosixPath
from posixpath import join, normpath
from time import monotonic

from violet_mother_message_table import IMAGE, accepted_trace, source_stamp
from violet_mother_model_closure import RIG
from violet_mother_motion_root import DESCRIPTOR, MOTION_OWNER, OBSERVED, RESOURCE, accepted_owners, verify_owner_reads
from violet_mother_motion_slot import KEY, ROOT_REPORT_SHA, accepted_descriptor, nonoverlapping, table_blocks
from violet_scene_bedroom_mother_actor import direct_strings
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv
from violet_scene_room_family import read_member
from za_native_hotel_pose import storage_widths
from za_native_mother_motion_compare import scoped_motion


MAX_MEMBERS, MAX_LEAF, MAX_DECODED = 256, 256 << 10, 8 << 20
MAX_SLOTS, MAX_VECTOR, MAX_WITNESSES = 24, 24, 24
ANIMATION_SUFFIXES = {'.tranm', '.tracp', '.tracl', '.tracn', '.tracs'}
MOTION_FOLDER = PurePosixPath(DESCRIPTOR).parent.as_posix()


def exact_path(literal):
    if not RESOURCE.fullmatch(literal):
        return None
    path = literal if literal.startswith('chara/') else normpath(join(MOTION_FOLDER, literal))
    return path if path.startswith('chara/') and normpath(path) == path else None


def fits(table, protected):
    return 0 < len(table.slots) <= MAX_SLOTS and any(table.slots) and nonoverlapping([*protected, *table_blocks(table)])


def rooted_tables(root):
    protected = [('root_offset', 0, 4), *table_blocks(root)]
    yield (), root
    for slot, width in storage_widths(root).items():
        if width != 4 or (root.at + root.slots[slot]) % 4:
            continue
        try:
            at = root.pointer(slot, required=True)
            if at < root.at + root.byte_size or not nonoverlapping([*protected, ('target', at, at + 4)]):
                continue
            try:
                child = root.reader.table(at)
                if fits(child, protected):
                    yield (slot,), child
            except ValueError:
                root.reader.budget.check()
            count = root.reader.unpack('I', at)
            if not 0 < count <= MAX_VECTOR:
                continue
            records = root.vector(slot, MAX_VECTOR, required=True)
            end = at + 4 * (count + 1)
            if len(records) != len(set(records)) or any(offset < end for offset in records):
                continue
            children = [root.reader.table(offset) for offset in records]
            bounds = [*protected, ('vector_directory', at, end)]
            if all(fits(child, bounds) for child in children) and nonoverlapping(
                    [*bounds, *(block for child in children for block in table_blocks(child))]):
                yield from (((slot, index), child) for index, child in enumerate(children))
        except ValueError:
            root.reader.budget.check()


def examine(payload, key, members, budget):
    try:
        root = _Reader(memoryview(payload), budget).root
        fits_root = fits(root, [('root_offset', 0, 4)])
    except ValueError:
        budget.check()
        fits_root = False
    if not fits_root:
        return 'unrecognized_bounded_envelope', []
    found = []
    for route, table in rooted_tables(root):
        protected = [('root_offset', 0, 4), *table_blocks(root)]
        if route:
            protected.extend(table_blocks(table))
        if len(route) == 2:
            vector = root.pointer(route[0], required=True)
            protected.append(('vector_directory', vector, vector + 4 * (root.reader.unpack('I', vector) + 1)))
        paths = {}
        for slot, literal in direct_strings(table).items():
            path = exact_path(literal)
            if path is None:
                continue
            at = table.pointer(slot, required=True)
            if nonoverlapping([*protected, ('resource', at, at + 5 + len(literal))]):
                paths[slot] = path
        for slot, path in paths.items():
            target = fnv(path)
            suffix = PurePosixPath(path).suffix
            if suffix not in ANIMATION_SUFFIXES or target == key or target not in members:
                continue
            if len(found) == MAX_WITNESSES:
                raise ValueError('The bounded motion reference witness limit was exceeded')
            found.append({'source_member_key': f'{key:016x}', 'root_to_table_slots': route,
                          'length_prefixed_resource_field': slot, 'exact_same_owner_path': path,
                          'target_member_key': f'{target:016x}', 'resource_suffix': suffix,
                          'same_table_known_mother_rig_reference': RIG in paths.values()})
    return 'rooted_table_shape', found


def inspect_owner(archive, owner_entries, descriptor, budget):
    if not 0 < len(owner_entries) <= MAX_MEMBERS:
        return {'status': 'exact_owner_member_count_outside_bound', 'indexed_members': len(owner_entries),
                'decoded_bytes': len(descriptor), 'rooted_clip_references': []}
    bounds, references, entries = Counter(), [], {}
    total = len(descriptor)
    for key in owner_entries:
        entry, _ = archive.member(MOTION_OWNER, key, decode=False)
        if entry is None:
            raise ValueError('A member in the verified pack index disappeared')
        entries[f'{key:016x}'] = entry
        bounds[f'encoding_{entry["encoding"]}'] += 1
        if key == KEY:
            payload = descriptor
        else:
            width = entry['decoded_size_declared']
            if entry['encoding'] not in ('stored', 'oodle') or not 0 < width <= min(MAX_LEAF, MAX_DECODED - total):
                bounds['members_withheld_by_bounds_or_encoding'] += 1
                continue
            _, payload, reason = read_member(archive, MOTION_OWNER, key, MAX_LEAF)
            if reason or len(payload) != width:
                raise ValueError('A bounded motion-owner member did not decode to its declared extent')
            total += width
        kind, hits = examine(payload, key, owner_entries, budget)
        bounds[kind] += 1
        if len(references) + len(hits) > MAX_WITNESSES:
            raise ValueError('The bounded motion reference witness limit was exceeded')
        references.extend(hits)
    for row in references:
        row['target_index_metadata'] = entries[row['target_member_key']]
    return {'status': 'same_owner_resource_references' if references else 'no_anchored_clip_relation_within_bounds',
            'indexed_members': len(owner_entries), 'decoded_bytes': total, 'bounded_type_shape_counts': dict(bounds),
            'rooted_clip_references': references}


def main():
    accepted_owners()
    descriptor, proof = accepted_descriptor()
    trace = accepted_trace()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 18
    if archive_members(IMAGE, before[0], {KEY}, budget)[KEY] != [MOTION_OWNER]:
        raise ValueError('The exact base-motion descriptor owner changed')
    start, size, ordinal, millis = OBSERVED[MOTION_OWNER]
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if verify_owner_reads(archive, trace) != proof:
            raise ValueError('Expected the exact original kitchen model and motion group')
        payload = scoped_motion(archive, MOTION_OWNER, DESCRIPTOR, (start, size),
                                [(ordinal, start, start + size, millis)], descriptor['member'])
        _, _, indexed = archive.read_pack(MOTION_OWNER, maximum_width=size)
        result = inspect_owner(archive, indexed, payload, budget)
        if set(archive.opened) != {MOTION_OWNER} or archive.total_read != size:
            raise ValueError('The probe exceeded its one exact physical owner')
    if references := result['rooted_clip_references']:
        canonical = archive_members(IMAGE, before[0], {int(row['target_member_key'], 16) for row in references}, budget)
        for row in references:
            row['unique_catalogue_owner_matches'] = canonical[int(row['target_member_key'], 16)] == [MOTION_OWNER]
    if source_stamp(IMAGE) != before:
        raise ValueError('The original Violet resource source changed')
    print(json.dumps({'accepted_root_receipt_sha256': ROOT_REPORT_SHA, 'base_motion_owner_bytes': size,
                      'original_body_model_and_motion_group_ordinals': [324, 325, 326], **result,
                      'body_clip_playback_selector_verified': False,
                      'clip_duration_or_native_actor_binding_verified': False, 'staged_files': 0}, indent=2), flush=True)


if __name__ == '__main__':
    main()
