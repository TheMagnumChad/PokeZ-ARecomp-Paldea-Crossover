"""Inspect the exact shared house model and collider plus bounded private dependencies."""
from collections import Counter
import json
from math import isfinite
from pathlib import Path, PurePosixPath
import re
import struct
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_collision_index import indexes
from violet_scene_collision_tags import inspect_tagged
from violet_scene_collision_tna import decode_tna
from violet_scene_collision_type_audit import string_table, type_sections
from violet_scene_collision_convert import data_range
from violet_scene_dependencies import Archive, DATA, MiB, _Budget, archive_members, fnv, model_mesh_refs
from violet_scene_legacy_geometry import vertex
from violet_scene_room_family import ROOM, read_member
from violet_scene_stage import asset_path, extra_witnesses, source_stamp
from violet_scene_station_assets import receipt


EXTRA_LIMIT = 3
REFERENCE_LIMIT = 48
DECODE_LIMIT = 12 * MiB
SECTION_LIMIT = 128
VERTEX_LIMIT = 4096
MODEL = 'trinity_ModelComponent'
COLLISION = 'trinity_CollisionComponent'
LEGACY_SECTION = 'hkcdStaticMeshTree::Section'
NATIVE_SECTION = 'hknpMeshShape::GeometrySection'


def selected_paths(closure):
    if closure['room_catalogue_token'] != ROOM or not closure['source_unchanged']:
        raise ValueError('house_scene_receipt_changed')
    row, = [entry for entry in closure['children'] if entry['catalogue_label_role'] == 'obj']
    scene = row['scene']
    if (row['status'] != 'exact_child_scene_envelope_validated' or scene['same_payload_as_event_root']
            or scene['model_component_count'] != 1 or scene['collision_component_count'] != 1
            or fnv(row['selected_path']) != int(scene['member_hash'], 16)):
        raise ValueError('house_model_collision_witness_changed')
    paths = {}
    for role, suffix in ((MODEL, '.trmdl'), (COLLISION, '.trcol')):
        witness, = [edge for edge in scene['typed_component_path_witnesses'] if edge['role'] == role]
        path, = witness['candidate_paths']
        if not asset_path(path).endswith(suffix):
            raise ValueError('house_component_path_role_mismatch')
        paths[role] = path
    return row, paths


def section_extents(contents, items):
    start, end = data_range(contents)
    data = memoryview(contents)[start:end]
    sections = [row for row in items if row['type_name'] == LEGACY_SECTION]
    report = {'section_aabb_candidates': [], 'section_bounds_verified_against_packed_vertices': False}
    if len(sections) != 1:
        return report
    (section,) = sections
    begin, count = section['data_offset'], section['count']
    after = min((item['data_offset'] for item in items if item['data_offset'] > begin), default=len(data))
    if not 0 < count <= SECTION_LIMIT or after - begin != 96 * count:
        return dict(report, candidate_96_byte_section_layout=False)
    boxes = []
    for index in range(count):
        node = begin + index * 96
        low = struct.unpack_from('<3f', data, node + 16)
        high = struct.unpack_from('<3f', data, node + 32)
        if not all(isfinite(a) and isfinite(b) and -1e5 < a <= b < 1e5 for a, b in zip(low, high)):
            return dict(report, candidate_96_byte_section_layout=True, candidate_aabb_values_valid=False)
        boxes.append((low, high))
    report.update(candidate_96_byte_section_layout=True, candidate_aabb_values_valid=True,
                  section_aabb_candidates=[{'section': i, 'local_extents': [b - a for a, b in zip(lo, hi)]}
                                           for i, (lo, hi) in enumerate(boxes)])
    packed = [row for row in items if row['type_name'] == 'unsigned int']
    faces = [row for row in items if row['type_name'] == 'hkcdStaticMeshTree::Primitive']
    if count != 1 or len(packed) != 1 or len(faces) != 1:
        return report
    item, primitive = packed[0], faces[0]
    vertex_at, vertices = item['data_offset'], item['count']
    following = min((row['data_offset'] for row in items if row['data_offset'] > vertex_at), default=len(data))
    if (primitive['data_offset'] != after or vertex_at != after + 4 * primitive['count']
            or not 0 < vertices <= VERTEX_LIMIT or vertex_at + 4 * vertices > following):
        return report
    origin = struct.unpack_from('<3f', data, begin + 48)
    steps = struct.unpack_from('<3f', data, begin + 60)
    if not all(isfinite(x) for x in origin) or not all(isfinite(x) and 0 < x < 100 for x in steps):
        return report
    points = [vertex(word, (11, 11, 10), origin, steps)
              for (word,) in struct.iter_unpack('<I', data[vertex_at:vertex_at + 4 * vertices])]
    low, high = boxes[0]
    verified = all(abs(min(axis) - a) <= 2 * step and abs(max(axis) - b) <= 2 * step
                   for axis, a, b, step in zip(zip(*points), low, high, steps))
    return dict(report, packed_vertex_candidates=vertices, section_bounds_verified_against_packed_vertices=verified)


def collider_report(payload):
    tagged = inspect_tagged(payload)
    report = {'tag': tagged['tag_at_four'], 'tag_tree_validated': tagged['tag_tree_validated'],
              'sdk_tokens': tagged['sdk_tokens'], 'native_collision_verified': False}
    if not tagged['tag_tree_validated']:
        return report
    try:
        data, parts = type_sections(payload)
        sections = {tag['tag']: bytes(data[at:end]) for tag, at, end in parts if tag['tag'] in ('TST1', 'TNA1')}
        names, _ = string_table(sections['TST1'])
        name_slots = {slot: name for name, slots in names.items() for slot in slots}
        types, coverage = decode_tna(sections['TNA1'], name_slots, count_includes_null=False,
                                     split_high_prefix=True, allow_unambiguous_zero=True)
        index = indexes(payload, types)
        items = index['resolved_item_records']
        named = Counter()
        for item in items:
            named[item['type_name']] += item['count']
        report.update(tna_coverage=coverage, validated_item_index={k: v for k, v in index.items()
                                                                 if k != 'resolved_item_records'},
                      exact_collision_shape_item_types={name: count for name, count in named.items()
                                                        if name.startswith(('hknp', 'hkp')) and name.endswith('Shape')},
                      exact_section_item_counts={name: named[name] for name in (LEGACY_SECTION, NATIVE_SECTION)
                                                 if name in named})
        report.update(section_extents(payload, items))
    except (KeyError, ValueError, struct.error) as error:
        code = str(error) if re.fullmatch(r'[a-z_]{4,80}', str(error)) else None
        report.update(collision_metadata_reader_refused=type(error).__name__, refusal_reason=code)
    return report


def dependencies(archive, source, size, assets, model_path, budget):
    try:
        typed_count, mesh = model_mesh_refs(assets[model_path][1], model_path)
    except ValueError:
        budget.check()
        typed_count, mesh = None, {}
    seen = set()
    result = []
    attempts = 0
    limits = set()
    for _ in range(EXTRA_LIMIT + 1):
        witnesses = extra_witnesses(assets, assets, budget)
        witnesses.update({(model_path, raw): paths for raw, paths in mesh.items() if not set(paths) & assets.keys()})
        open_rows = {key: paths for key, paths in witnesses.items() if key not in seen}
        if not open_rows:
            break
        if len(seen) + len(open_rows) > REFERENCE_LIMIT:
            limits.add('dependency_reference_limit')
            break
        seen.update(open_rows)
        owners = archive_members(source, size, {fnv(path) for paths in open_rows.values() for path in paths}, budget)
        for (parent, literal), paths in sorted(open_rows.items()):
            hits = [(path, owners[fnv(path)][0]) for path in paths if len(owners[fnv(path)]) == 1]
            row = {'source': parent, 'witness': literal}
            result.append(row)
            if len(hits) != 1 or any(len(owners[fnv(path)]) > 1 for path in paths):
                row['status'] = 'no_unambiguous_archive_owner'
                continue
            path, pack = hits[0]
            row.update(logical_path=path, owner_pack=pack)
            suffix = PurePosixPath(path).suffix
            if suffix not in ('.trmsh', '.trmbf', '.trmtr'):
                row['status'] = 'unique_directory_owner_only'
                continue
            if path in assets:
                row['status'] = 'already_decoded_exact_member'
                continue
            if attempts >= EXTRA_LIMIT:
                limits.add('additional_decode_limit')
                row['status'] = 'additional_decode_limit'
                continue
            attempts += 1
            remaining = DECODE_LIMIT - sum(len(payload) for _, payload in assets.values())
            try:
                entry, payload, error = read_member(archive, pack, fnv(path), remaining)
            except (KeyError, ValueError):
                budget.check()
                row['status'] = 'dependency_pack_bounds_refused'
                continue
            if error:
                row['status'] = error
                continue
            assets[path] = (entry, payload)
            row['status'] = 'exact_member_decoded'
    return {'typed_model_mesh_reference_count': typed_count, 'bounded_dependency_witnesses': result,
            'additional_decode_attempts': attempts, 'limits_reached': sorted(limits)}


def main():
    scene, paths = selected_paths(receipt(DATA / 'violet-room-child-closure-a-t04-i01-02.json'))
    source = DATA / 'violet/extracted/v400/romfs/romfs.bin'
    before = source_stamp(source)
    budget = _Budget()
    budget.deadline = monotonic() + 16
    key = int(scene['scene']['member_hash'], 16)
    owners = archive_members(source, before[0], {key} | {fnv(path) for path in paths.values()}, budget)
    if owners[key] != [scene['selected_owner_pack']] or any(len(owners[fnv(path)]) != 1 for path in paths.values()):
        raise ValueError('house_exact_directory_ownership_changed')
    with source.open('rb') as stream:
        archive = Archive(source, stream, budget)
        if key not in archive.read_pack(scene['selected_owner_pack'])[2]:
            raise ValueError('house_exact_scene_missing_from_owner')
        assets = {}
        for path in paths.values():
            key = fnv(path)
            entry, payload, error = read_member(archive, owners[key][0], key, DECODE_LIMIT)
            if error:
                raise ValueError(error)
            assets[path] = (entry, payload)
        collision = collider_report(assets[paths[COLLISION]][1])
        extra = dependencies(archive, source, before[0], assets, paths[MODEL], budget)
    if before != source_stamp(source):
        raise ValueError('house_source_changed_during_probe')
    result = {'source_scene': scene['selected_path'], 'typed_component_paths': paths,
              'decoded_members': [dict(entry, logical_path=path) for path, (entry, _) in assets.items()],
              'collision': collision, **extra, 'source_unchanged': True,
              'room_entry_or_traversal_verified': False}
    with (DATA / 'violet-house-a02-dependency-proof-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps({'exact_members_decoded': len(assets), 'collision_tag': collision['tag'],
                      'collision_sdk_tokens': collision['sdk_tokens'],
                      'exact_collision_shape_item_types': collision.get('exact_collision_shape_item_types'),
                      'exact_section_item_counts': collision.get('exact_section_item_counts'),
                      'bounds_verified_against_packed_vertices': collision.get('section_bounds_verified_against_packed_vertices'),
                      'limits_reached': extra['limits_reached'], 'room_entry_or_traversal_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        code = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,80}', str(error)) else None
        print(json.dumps({'violet_house_dependency_probe_failed': type(error).__name__, 'reason': code}), flush=True)
        raise SystemExit(1) from None
