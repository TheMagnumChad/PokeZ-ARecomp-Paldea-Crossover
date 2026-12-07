"""Inspect the four previously witnessed Mother body-motion members for rooted links."""

from collections import deque
from hashlib import sha256
import json
import re
from time import monotonic

from violet_mother_body_clip_binding import exact_path, examine
from violet_mother_message_table import IMAGE, accepted_trace, source_stamp
from violet_mother_motion_root import MOTION_OWNER, OBSERVED, accepted_owners, verify_owner_reads
from violet_mother_motion_slot import KEY, ROOT_REPORT_SHA, accepted_descriptor, nonoverlapping, table_blocks
from violet_scene_bedroom_mother_actor import direct_strings
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv, vector
from violet_scene_room_family import read_member
from za_native_hotel_pose import storage_widths
from za_native_station_profile_diff import bounded_bytes
from za_native_trace_packs import PRIVATE


PRIOR = 'paldea-unified-violet-mother-body-clip-binding-01'
PRIOR_SHA = '3a72e0e82455b85e86444934c7396c55bfb46cb96ee0bba1375a0cc80b797a12'
SOURCE = 0x40CB41C370AD7FA3
CORE = {0x40CB3FC370AD7C3D: '.tracp', 0x40CB43C370AD8309: '.tracl', 0x40CB3CC370AD7724: '.tracs'}
MAX_DECODED = 320 << 10
MAX_DEPTH, MAX_TABLES, MAX_VECTOR, MAX_SLOTS = 4, 512, 256, 48
MAX_LINKS, MAX_STATE_SAMPLES = 32, 12
STATE_TOKEN = re.compile(r'(?i)(?:^|[^a-z])(idle|wait|stand|talk|greet)(?:[^a-z]|$)')
SAFE_LABEL = re.compile(r'[A-Za-z0-9_.:-]{1,72}')


def accepted_body_edges():
    run = PRIVATE / 'runs' / PRIOR
    raw = bounded_bytes(run / 'child.log', 64 << 10)
    job = json.loads(bounded_bytes(run / 'profile.json', 64 << 10))
    if (sha256(raw).hexdigest() != PRIOR_SHA or (job['label'], job['status'], job['exit_code']) != (PRIOR, 'passed', 0)
            or not all(job[name] is True for name in ('all_children_exited', 'lease_released'))):
        raise ValueError('Expected the passed exact body-motion reference run')
    prior = json.loads(raw)
    if (prior['accepted_root_receipt_sha256'] != ROOT_REPORT_SHA or prior['base_motion_owner_bytes'] != OBSERVED[MOTION_OWNER][1]
            or prior['original_body_model_and_motion_group_ordinals'] != [324, 325, 326]
            or prior['indexed_members'] != 164 or len(prior['rooted_clip_references']) != 6):
        raise ValueError('The original body/model motion grouping changed')
    body = [row for row in prior['rooted_clip_references'] if int(row['source_member_key'], 16) == SOURCE]
    if (len(body) != 3 or {int(row['target_member_key'], 16): row['resource_suffix'] for row in body} != CORE
            or any(not row['unique_catalogue_owner_matches'] or fnv(row['exact_same_owner_path']) != int(row['target_member_key'], 16)
                   for row in body)):
        raise ValueError('Expected the three independently witnessed body resources')
    return body


def table_fits(table, protected):
    return 0 < len(table.slots) <= MAX_SLOTS and any(table.slots) and nonoverlapping([*protected, *table_blocks(table)])


def descend(table, slot, protected, stats):
    reader = table.reader
    at = table.pointer(slot, required=True)
    if at < table.at + table.byte_size or not nonoverlapping([*protected, ('target', at, at + 4)]):
        return []
    try:
        child = reader.table(at)
        if table_fits(child, protected):
            return [(None, child, protected)]
    except ValueError:
        reader.budget.check()
    count = reader.unpack('I', at)
    if not 0 < count <= MAX_VECTOR:
        return []
    offsets = table.vector(slot, MAX_VECTOR, required=True)
    stop = at + 4 * (count + 1)
    if len(set(offsets)) != count or any(child_at < stop for child_at in offsets):
        return []
    children = [reader.table(child_at) for child_at in offsets]
    bounds = [*protected, ('vector_directory', at, stop)]
    if not all(0 < len(child.slots) <= MAX_SLOTS and any(child.slots) for child in children) or not nonoverlapping(
            [*bounds, *(span for child in children for span in table_blocks(child))]):
        return []
    stats['validated_table_vectors'] += 1
    return [(index, child, bounds) for index, child in enumerate(children)]


def shape_links(payload, origin, members, budget):
    try:
        reader = _Reader(memoryview(payload), budget)
        rooted = table_fits(reader.root, [('root_offset', 0, 4)])
    except ValueError:
        budget.check()
        rooted = False
    if not rooted:
        return {'root_layout': 'unrecognized_bounded_envelope', 'exact_owner_member_links': []}
    queue = deque([((), reader.root, [('root_offset', 0, 4)])])
    visited, links, labels = set(), [], []
    stats = {'validated_table_vectors': 0, 'state_like_string_fields': 0,
             'table_bound_reached': False, 'validated_links_withheld_by_limit': 0}
    while queue:
        route, table, ranges = queue.popleft()
        if table.at in visited:
            continue
        if len(visited) == MAX_TABLES:
            stats['table_bound_reached'] = True
            break
        visited.add(table.at)
        protected = [*ranges, *table_blocks(table)]
        strings = {}
        for slot, text in direct_strings(table).items():
            pointer = table.pointer(slot, required=True)
            if nonoverlapping([*protected, ('string', pointer, pointer + 5 + len(text))]):
                strings[slot] = text
        states = [{'field_slot': slot, 'label': name} for slot, name in strings.items()
                  if SAFE_LABEL.fullmatch(name) and STATE_TOKEN.search(name)]
        stats['state_like_string_fields'] += len(states)
        if states and len(labels) < MAX_STATE_SAMPLES:
            labels.append({'route': route, 'fields': states[:4]})
        found = set()
        for slot, literal in strings.items():
            path = exact_path(literal)
            if path and (target := fnv(path)) in members and target != origin:
                found.add((slot, target, 'length_prefixed_path', path))
        for slot, width in storage_widths(table).items():
            field = table.at + table.slots[slot]
            if width == 8 and field % 8 == 0:
                target = table.scalar(slot, 'Q')
                if target in members and target != origin:
                    found.add((slot, target, 'exact_u64_member_key', None))
            if width != 4 or field % 4 or slot in strings:
                continue
            try:
                count, start = vector(table, slot, 8, MAX_VECTOR)
                if count >= 2 and start % 8 == 0 and nonoverlapping([*protected, ('u64_vector', start - 4, start + 8 * count)]):
                    keys = [reader.unpack('Q', start + 8 * index) for index in range(count)]
                    if len(set(keys)) >= 2 and all(key in members for key in keys):
                        found.update((slot, key, 'exact_u64_member_vector', None) for key in keys if key != origin)
                        continue
            except ValueError:
                budget.check()
            if len(route) == MAX_DEPTH:
                continue
            try:
                next_tables = descend(table, slot, protected, stats)
                capacity = MAX_TABLES - len(visited) - len(queue)
                if len(next_tables) > capacity:
                    stats['table_bound_reached'] = True
                queue.extend(((*route, (slot, index)), child, spans) for index, child, spans in next_tables[:capacity])
            except ValueError:
                budget.check()
        for slot, target, witness, path in sorted(found):
            if len(links) == MAX_LINKS:
                stats['validated_links_withheld_by_limit'] += 1
                continue
            links.append({'route': route, 'field_slot': slot, 'witness': witness, 'exact_path': path,
                          'target_member_key': f'{target:016x}', 'same_table_state_like_fields': states[:4]})
    return {'root_layout': 'bounded_rooted_table',
            'present_root_slots': [index for index, offset in enumerate(reader.root.slots) if offset],
            'visited_tables': len(visited), 'scope_counters': stats, 'state_like_label_samples': labels,
            'exact_owner_member_links': links}


def require_body_edges(reproduced, body):
    expected = [dict(source_member_key=row['source_member_key'],
                     root_to_table_slots=tuple(row['root_to_table_slots']),
                     length_prefixed_resource_field=row['length_prefixed_resource_field'],
                     exact_same_owner_path=row['exact_same_owner_path'], target_member_key=row['target_member_key'],
                     resource_suffix=row['resource_suffix'],
                     same_table_known_mother_rig_reference=row['same_table_known_mother_rig_reference'])
                for row in body]
    if reproduced != expected:
        raise ValueError('The original body-container edges did not reproduce')


def inspect_core_members(archive, indexed, body, budget):
    known = {int(row['target_member_key'], 16): row['target_index_metadata'] for row in body}
    material = []
    total = 0
    for key in (SOURCE, *CORE):
        indexed_entry, _ = archive.member(MOTION_OWNER, key, decode=False)
        if (key not in indexed or indexed_entry is None or indexed_entry != known.get(key, indexed_entry)
                or indexed_entry['encoding'] not in ('stored', 'oodle')
                or not 0 < indexed_entry['decoded_size_declared'] <= MAX_DECODED - total):
            raise ValueError('A required core member was absent, changed or outside the aggregate decode cap')
        entry, payload, reason = read_member(archive, MOTION_OWNER, key, MAX_DECODED - total)
        if reason or len(payload) != indexed_entry['decoded_size_declared']:
            raise ValueError('A required core member did not decode exactly')
        total += len(payload)
        if key == SOURCE:
            _, reproduced = examine(payload, key, indexed, budget)
            require_body_edges(reproduced, body)
        info = shape_links(payload, key, indexed, budget)
        for link in info['exact_owner_member_links']:
            target = int(link['target_member_key'], 16)
            link['target_index_metadata'], _ = archive.member(MOTION_OWNER, target, decode=False)
        material.append({'body_resource_suffix': CORE.get(key), 'source_metadata': entry, **info})
    return material, total


def main():
    body = accepted_body_edges()
    accepted_owners()
    _, prior_reads = accepted_descriptor()
    trace = accepted_trace()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 18
    wanted = {KEY, *CORE}
    owners = archive_members(IMAGE, before[0], wanted, budget)
    if any(owners[key] != [MOTION_OWNER] for key in wanted):
        raise ValueError('Exact known paths no longer map to one motion owner')
    size = OBSERVED[MOTION_OWNER][1]
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if verify_owner_reads(archive, trace) != prior_reads:
            raise ValueError('The original motion and visible model owner group changed')
        _, _, indexed = archive.read_pack(MOTION_OWNER, maximum_width=size)
        if len(indexed) != 164:
            raise ValueError('The bounded one-owner member inventory changed')
        resources, total = inspect_core_members(archive, indexed, body, budget)
        if set(archive.opened) != {MOTION_OWNER} or archive.total_read != size:
            raise ValueError('The body-motion probe exceeded one previously read owner')
    targets = {int(edge['target_member_key'], 16) for asset in resources for edge in asset['exact_owner_member_links']}
    if targets:
        owners = archive_members(IMAGE, before[0], targets, budget)
        for asset in resources:
            for edge in asset['exact_owner_member_links']:
                edge['unique_catalogue_owner_matches'] = owners[int(edge['target_member_key'], 16)] == [MOTION_OWNER]
    if source_stamp(IMAGE) != before:
        raise ValueError('The original source changed')
    print(json.dumps({'accepted_body_reference_report_sha256': PRIOR_SHA, 'physical_owner_bytes': size,
                      'decoded_members': len(resources), 'decoded_bytes': total, 'body_resources': resources,
                      'shape_scope': {'maximum_table_depth': MAX_DEPTH, 'maximum_tables_per_resource': MAX_TABLES,
                                      'maximum_vector_entries': MAX_VECTOR, 'maximum_decoded_bytes': MAX_DECODED},
                      'live_state_selector_duration_or_actor_binding_verified': False, 'staged_files': 0}, indent=2), flush=True)


if __name__ == '__main__':
    main()
