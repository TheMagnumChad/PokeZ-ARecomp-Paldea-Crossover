"""Inspect one original Academy event scene for the verified Violet map-change field pattern."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import re
import struct
from time import monotonic

from violet_academy_lobby_entry_owners import EXACT_LOBBY
from violet_estate_reminder_owner import capture_cut
from violet_opening_yard_owners import checked_replay
from violet_retained_field_owners import fingerprints
from violet_scene_academy_event_probe import target
from violet_scene_academy_parent_probe import OWNER, known_members, sealed
from violet_scene_bedroom_exit_pose import MAP_CHANGE, OBJECT_TEMPLATE, POINT, PROPERTY_SHEET
from violet_scene_bedroom_mother_actor import catalogue_path, direct_strings, lineage, nested_reader
from violet_scene_compose import OBJECT_LIMIT, object_graph
from violet_scene_dependencies import Archive, DATA, MiB, _Budget, _Reader, archive_members, fnv
from violet_scene_enrollment_attribution import IMAGE, PRIVATE, bounded, json_input, require
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_hotel_door_points import pose_fields
from za_native_station_asset_identity import member_coverage


EVENT_PATH, EVENT_KEY, EVENT_META = target('event')
EVENT_RECEIPT = 'b33f62b48db431a3129a29a760566e580c09482369ba39f9f26d3d4fa818a447'
EVENT_SHA = '95af3706b4201b5795bef27a8d3a6c06ab8d0a26cc5fdaec4e8c09166e599745'
BEDROOM_JOB = 'paldea-unified-violet-bedroom-exit-pose-01'
BEDROOM_SHA = '91cec801741d1838366336ad75326a38cc5a3abab7080959558b2a9086d9c95a'
MAP_TEMPLATE = 'world/obj_template/parts/event/event_map_change_/event_map_change.trsot'
MAP_EVENT, MAP_CATEGORY = 'event_map_change', 'event_category_map_change'
PACK_SPAN = EXACT_LOBBY[1:3]
CHECKPOINT = 'bedroom-route-academy-lobby-save-01'
INDEX_SHA = 'e5f24a618efe78c2ceb9baa1a9fb3a28ab4bcb731cb40a6f64d74af61536c3e2'
CONTROLS = {
    'bedroom-route-academy-lobby-exit-facing-01': (
        '609da4502c9f8ca685e69db7b0cc576e057f346bd3c26c59ab9af4dd510b5d5f',
        'a890bb416093b3765c50f82253666ec742cfe83e9c990d640c9cad7bf2bf4318', 1177, CHECKPOINT, 40937,
        ('f04080.png', '000e938a2f745b8bb5d074fff22357a0b095b0badb0092d167fa8a3e811742df'),
        ('f05580.png', '8f4665f7563f720a5487778bd43a74fdfed00414bafe013bde74ab05b67e1e5a')),
    'bedroom-route-academy-lobby-exit-01': (
        '009ee70ce873fc131cd2dd2407dc58a4a71af2cf7eaa216c711194d2726a5dbc',
        '1c4b642fadb218baba74467991bcba4cdcdf959d1ce00bb917d39ba2ac1db119', 707, CHECKPOINT, 40765,
        ('f04080.png', '9a9c09da3f38625af4b408e51964e98e7ebc4a2a77ff0720159444d95873ceec'),
        ('f05580.png', 'ed4381880a4843accb5ad4eeb0b9840b91025e06dc3a40dbe304749e918eaba0')),
}


def authority():
    proof = sealed('violet-academy-progression-witness-01.json', EVENT_RECEIPT)
    expected = dict(EVENT_META, decoded_sha256=EVENT_SHA)
    row = known_members()[EVENT_PATH]
    require(proof['logical_path'] == EVENT_PATH and proof['member'] == expected and proof['source_unchanged'] is True
            and row['role'] == 'event' and row['member'] == EVENT_META and fnv(EVENT_PATH) == EVENT_KEY,
            'academy_return_exact_event_receipts_changed')
    raw, _ = bounded(PRIVATE / 'runs' / BEDROOM_JOB / 'child.log', 32 * 1024)
    require(sha256(raw).hexdigest() == BEDROOM_SHA, 'academy_return_bedroom_field_control_changed')
    bedroom = json.loads(raw)
    fields = {(row['type'], tuple(row['node_path']), tuple(row['field_path']), row['literal'])
              for row in bedroom['typed_pointer_witnesses'] if row['region'] == 'nested'}
    require(bedroom['entrance_template_relationship'] == 'same_typed_node'
            and bedroom['canonical_template_path_candidate'] == MAP_TEMPLATE
            and {(OBJECT_TEMPLATE.decode(), (1,), (1,), MAP_EVENT), (OBJECT_TEMPLATE.decode(), (1,), (2,), MAP_CHANGE),
                 (PROPERTY_SHEET.decode(), (1, 0), (0,), MAP_CATEGORY)} <= fields,
            'academy_return_bedroom_exact_field_pattern_changed')
    prior = proof['event']
    return expected, (prior['root_objects'], prior['reachable_nodes'], prior['component_counts'])


def checked_reads(*, through_final_capture=False):
    retained = fingerprints()
    reads, baselines = {}, []
    start, size = PACK_SPAN
    for label, (receipt, trace, count, checkpoint, millis, doorway, final) in CONTROLS.items():
        report, rows, stat = checked_replay(label, (receipt, trace, count, checkpoint), retained)
        first, last = [capture_cut(label, report, stat, frame) for frame in (doorway, final)]
        require(rows[345] == (346, start, size, millis) and 0 < millis < first < last
                and report['bound_sha256']['source_romfs_index'] == INDEX_SHA,
                'academy_return_exact_native_room_read_changed')
        if through_final_capture:
            reads[label] = [(ordinal, at, at + width, ms) for ordinal, at, width, ms in rows if ms <= last]
        else:
            reads[label] = [(346, start, start + size, millis)]
        baselines.append(report['baseline'])
    require(baselines[0] == baselines[1] and baselines[0]['run'] == 'resume-academy-lobby-01',
            'academy_return_native_lobby_checkpoint_changed')
    return reads


def inspect_anchor(data, budget, *, expected_types=None):
    reader = _Reader(memoryview(data), budget)
    roots = reader.root.vector(4, OBJECT_LIMIT, required=True)
    graph = object_graph(reader, roots)
    kinds = Counter(row[1] for row in graph.values())
    if expected_types is not None:
        actual = {kind.decode('ascii'): count for kind, count in kinds.items()}
        require((len(roots), len(graph), actual) == expected_types, 'academy_return_exact_event_graph_changed')

    def fields(at):
        body = nested_reader(reader, graph[at])
        return direct_strings(body.root) if body else None

    templates = [(at, fields(at)) for at, row in graph.items() if row[1] == OBJECT_TEMPLATE]
    matches = [(at, values[0]) for at, values in templates if values and values.get(0)
               and values.get(1) == MAP_EVENT and catalogue_path(EVENT_PATH, values.get(2, '')) == MAP_TEMPLATE]
    unread = sum(values is None for _, values in templates)
    report = {'matching_templates': len(matches), 'template_payloads_unread': unread,
              'static_anchor_status': 'multiple_map_change_templates' if len(matches) > 1
              else 'template_uniqueness_unresolved' if unread else 'no_matching_map_change_template'}
    if len(matches) != 1 or unread:
        return report

    at, name = matches[0]
    def path(node):
        return [ordinal for _, ordinal in lineage(roots, graph, node)]

    sheet_nodes = [child for child in graph[at][5] if graph[child][1] == PROPERTY_SHEET]
    sheets = [(child, fields(child)) for child in sheet_nodes]
    categories = [(child, values) for child, values in sheets if values and values.get(0) == MAP_CATEGORY]
    report.update(static_anchor_status='unique_static_map_change_template', template_node_path=path(at),
                  template_identifier=name, template_resource=MAP_TEMPLATE, linked_property_sheets=len(sheets),
                  map_change_category_sheets=len(categories))
    if len(categories) != 1 or any(values is None for _, values in sheets):
        return dict(report, point_reference_status='no_unambiguous_map_change_property_sheet')

    sheet, values = categories[0]
    references = {slot: value for slot, value in values.items() if slot != 0 and re.fullmatch(r'[A-Za-z0-9_]{1,96}', value)}
    points = [(node, fields(node)) for node, row in graph.items() if row[1] == POINT] if references else []
    joins = [(slot, node, value) for slot, value in references.items() for node, point in points
             if point and point.get(0) == value]
    report.update(property_node_path=path(sheet), direct_property_reference_fields=len(references),
                  matching_scene_point_links=len(joins))
    if any(point is None for _, point in points):
        return dict(report, point_reference_status='scene_point_uniqueness_unresolved')
    if len(joins) != 1:
        return dict(report, point_reference_status='ambiguous_point_reference' if joins
                    else 'no_exact_linked_scene_point_name')

    slot, node, name = joins[0]
    body = nested_reader(reader, graph[node])
    _, vectors, _ = pose_fields(body.root, excluded=(0,))
    xyz = [item['values'] for item in vectors if item['slot'] == 1 and item['encoding'] == 'candidate_inline_float_words'
           and item['storage_span_bytes'] == 12]
    return dict(report, point_reference_status='unique_static_name_link', property_reference_slot=slot,
                scene_point_node_path=path(node), scene_point_identifier=name,
                scene_point_local_xyz_candidate=xyz[0] if len(xyz) == 1 else None)


def verify_academy_source_index():
    inputs = json_input(DATA / 'input-receipt.json')
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * MiB)
    require(inputs['violet_version'] == '4.0.0' and all(inputs[key] for key in (
            'offline', 'both_inputs_ready', 'source_files_unchanged')) and sha256(index).hexdigest() == INDEX_SHA,
            'academy_return_offline_source_index_changed')


def read_exact_academy_event(inspect):
    expected, expected_types = authority()
    reads = checked_reads()
    verify_academy_source_index()
    stamp = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 12
    require(archive_members(IMAGE, stamp[0], {EVENT_KEY}, budget)[EVENT_KEY] == [OWNER],
            'academy_return_unique_event_owner_changed')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == PACK_SPAN, 'academy_return_exact_room_owner_span_changed')
        archive.read_pack(OWNER, maximum_width=PACK_SPAN[1])
        coverage = {run: member_coverage(archive, OWNER, EVENT_PATH, trace) for run, trace in reads.items()}
        require(all(item and item['encoded_size'] == EVENT_META['encoded_bytes'] for item in coverage.values()),
                'academy_return_exact_member_residency_unverified')
        entry, payload, refusal = read_member(archive, OWNER, EVENT_KEY, EVENT_META['decoded_size_declared'])
        require(refusal is None and entry == expected and len(payload) == EVENT_META['decoded_size_declared']
                and tuple(archive.opened) == (OWNER,) and archive.total_read == PACK_SPAN[1],
                'academy_return_one_exact_event_decode_changed')
    result = inspect(payload, budget, expected_types=expected_types)
    require(source_stamp(IMAGE) == stamp, 'academy_return_original_source_changed')
    return result, entry, coverage


def main():
    result, entry, coverage = read_exact_academy_event(inspect_anchor)
    print(json.dumps(dict(result, member=entry, native_room_member_residency=coverage,
                          native_return_binding_verified=False, destination_semantics_and_world_frame_verified=False,
                          member_payloads_decoded=1, owner_packs_opened=1), allow_nan=False), flush=True)


def self_test():
    import sys
    from probe_world_resources import REFERENCE

    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_trinity_resource_metadata import Builder

    def named(strings, xyz=None):
        builder = Builder()
        fields = {slot: ('p', 0) for slot in strings}
        if xyz:
            fields[1] = ('12s', struct.pack('<3f', *xyz))
        root = builder.table(fields, max(fields) + 1)
        for slot, text in strings.items():
            builder.ref(root, slot, builder.raw_string(text.encode('ascii')))
        return builder.finish(root)

    def fixture(templates=1, points=1):
        builder = Builder()

        def node(kind, payload, children=()):
            at = builder.table({slot: ('p', 0) for slot in range(2 + bool(children))}, 2 + bool(children))
            builder.ref(at, 0, builder.raw_string(kind))
            builder.ref(at, 1, builder.blob(payload))
            if children:
                vector = builder.vector(len(children))
                builder.ref(at, 2, vector)
                for index, child in enumerate(children):
                    builder.entry(vector, index, node(*child))
            return at

        sheet = (PROPERTY_SHEET, named({0: MAP_CATEGORY, 1: 'testPoint'}))
        template = (OBJECT_TEMPLATE, named({0: 'testExit', 1: MAP_EVENT, 2: MAP_CHANGE}), (sheet,))
        point = (POINT, named({0: 'testPoint'}, (1.25, 0, -2.5)))
        ordered = [template] * templates + [point] * points
        root = builder.table({4: ('p', 0)}, 5)
        vector = builder.vector(len(ordered))
        builder.ref(root, 4, vector)
        for index, item in enumerate(ordered):
            builder.entry(vector, index, node(*item))
        return builder.finish(root)

    proven = inspect_anchor(fixture(), _Budget())
    assert proven['static_anchor_status'] == 'unique_static_map_change_template'
    assert proven['point_reference_status'] == 'unique_static_name_link'
    assert proven['scene_point_local_xyz_candidate'] == (1.25, 0., -2.5)
    assert inspect_anchor(fixture(templates=0), _Budget())['static_anchor_status'] == 'no_matching_map_change_template'
    assert inspect_anchor(fixture(templates=2), _Budget())['static_anchor_status'] == 'multiple_map_change_templates'
    assert inspect_anchor(fixture(points=2), _Budget())['point_reference_status'] == 'ambiguous_point_reference'
    print('Academy return-anchor synthetic unique, missing and ambiguous checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    try:
        self_test() if parser.parse_args().self_test else main()
    except (IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'violet_academy_return_anchor_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
