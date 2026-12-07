"""Report the exact lower footwear LOD declarations and material directory links."""

from argparse import ArgumentParser
import json
from pathlib import PurePosixPath
from time import monotonic

from story_avatar_binding_probe import child_rows, read_descriptor
from story_avatar_first_lod_remap import EXPECTED, verified_map
from story_avatar_first_lod_stage import KIND, NAME, PROOFS
from story_avatar_model_probe import PACK_CAP
from story_avatar_shared_trace import RUNS
from story_avatar_skin_lanes import ATTRIBUTES
from story_avatar_skin_probe import declared_layout, ordered_skeleton
from violet_scene_academy_render_closure import material_bindings
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv
from violet_scene_house_material_stage import read_text_field
from violet_scene_render_compare import inspect_envelope
from violet_scene_stage import asset_path, extra_witnesses, source_stamp
from za_native_field_members import receipt
from za_native_scene_delivery import ingredient
from za_native_station_asset_identity import archive_reads
from za_native_trace_packs import INPUT


RESOURCE_LIMIT = 32
TEXTURE_SUFFIXES = ('.bntx', '.trtex', '.trtbf')


def owner_edges(image, size, queries, budget):
    hash_paths = {}
    for paths in queries.values():
        for path in paths:
            key = fnv(path)
            if hash_paths.setdefault(key, path) != path:
                raise ValueError('Footwear dependency path hash collision')
    owner_index = archive_members(image, size, hash_paths, budget) if hash_paths else {}
    result = {}
    for literal, paths in queries.items():
        matches = [(path, owner) for path in paths for owner in owner_index[fnv(path)]]
        row = {'literal': literal, 'status': 'ambiguous_path_or_owner' if matches else 'no_exact_owner'}
        if len(matches) == 1:
            path, owner = matches[0]
            row.update(status='unique_directory_owner', logical_path=path, owner_pack=owner,
                       member_hash=f'{fnv(path):016x}')
        result[literal] = row
    return result


def slot10_rows(mesh, source_names, target_names, first_map):
    tables = child_rows(mesh, 10)
    if len(tables) > 32:
        raise ValueError('Lower-Lod footwear slot10 row cap')
    values = []
    for table in tables:
        row = {'present_slots': [slot for slot, value in enumerate(table.slots) if value],
               'inline_size': table.byte_size}
        if table.slots == [4, 8] and table.byte_size == 12:
            raw = table.scalar(0, 'I')
            donor = source_names[raw + 1] if raw + 1 < len(source_names) else None
            target = target_names.index(donor) - 1 if donor in target_names else None
            row.update(raw_slot0=raw, raw_companion_slot1=table.scalar(1, 'I'),
                       donor_joint_name_if_same_id_scheme=donor, za_raw_id_if_same_id_scheme=target,
                       first_lod_witnessed_id_pair=raw in first_map and first_map[raw] == target)
        values.append(row)
    return values


def lower_mesh(payload, names, first_map, first_attrs, budget):
    root = _Reader(memoryview(payload), budget).root
    sibling = read_text_field(root, 2)[2].decode('ascii')
    if '/' in sibling or not asset_path(sibling).endswith('.trmbf'):
        raise ValueError('Expected direct lower-Lod footwear buffer literal')
    meshes = child_rows(root, 1)
    if not 0 < len(meshes) <= 4:
        raise ValueError('Lower-Lod footwear mesh count outside scope')
    parts = []
    palette = []
    for mesh in meshes:
        part_records = child_rows(mesh, 4)
        if not 0 < len(part_records) <= 8:
            raise ValueError('Lower-Lod footwear part count outside scope')
        parts.extend(read_text_field(part, 3)[2].decode('ascii') for part in part_records)
        palette.append(slot10_rows(mesh, *names, first_map))
    info = {'buffer_literal': sibling, 'material_part_names': sorted(set(parts)), 'slot10_by_mesh': palette}
    try:
        stride, attrs, _ = declared_layout(payload, budget)
    except (ValueError, KeyError):
        budget.check()
        forms, _ = inspect_envelope(payload, budget)
        return dict(info, layout_status='first_lod_declaration_schema_not_reproduced', descriptor_envelope=forms)
    selected = {a['attribute_id']: (a['format_id'], a['offset'], a['span_to_next_attribute'])
                for a in attrs if a['attribute_id'] in ATTRIBUTES and a['attribute_instance'] == 0}
    return dict(info, declared_stride=stride, declared_attributes=attrs,
                layout_status='first_lod_declaration_schema_reproduced',
                matches_first_lod_stride_and_attributes=stride == 48 and attrs == first_attrs,
                matches_first_lod_xyz_and_skin_declarations=selected == ATTRIBUTES,
                slot10_uses_only_first_lod_witnessed_id_pairs=all(rows and all(
                    row.get('first_lod_witnessed_id_pair') is True for row in rows) for rows in palette))


def material_description(payload, logical, budget):
    root = _Reader(memoryview(payload), budget).root
    materials = child_rows(root, 1)
    if not 0 < len(materials) <= 16:
        raise ValueError('Footwear material row count outside scope')
    rows = []
    for material in materials:
        name = read_text_field(material, 0)[2].decode('ascii')
        shaders = child_rows(material, 1)
        try:
            labels = [read_text_field(shader, 0)[2].decode('ascii') for shader in shaders] if len(shaders) <= 4 else []
        except (ValueError, UnicodeDecodeError):
            budget.check()
            labels = []
        rows.append({'name': name, 'shader_label_strings': labels})
    bindings, failures, _ = material_bindings(payload, budget)
    folder = PurePosixPath(logical).parent
    queries = {binding['literal']: sorted({binding['literal'], str(folder / binding['literal'])})
               for binding in bindings}
    for (_, literal), paths in extra_witnesses({logical: (None, payload)}, (), budget).items():
        if literal.endswith(TEXTURE_SUFFIXES):
            queries[literal] = paths
    if len(queries) > RESOURCE_LIMIT:
        raise ValueError('Footwear material texture directory lookup exceeds cap')
    return {'materials': rows, 'texture_binding_fields': bindings, 'binding_parse_failures': failures}, queries


def audit(image, known, names, first_map, first_attrs, *, native, budget):
    stamp = source_stamp(image)
    wanted = ('material',) if native else ('lod1_mesh', 'lod2_mesh', 'material')
    edges = {role: known[role] for role in wanted}
    pack = known['model']['archive_member']['pack']
    direct = {fnv(edge['logical_path']): [pack] for edge in edges.values()}
    if len(direct) != len(edges) or any(edge['owner_pack'] != pack or edge['member_hash'] !=
                                      f'{fnv(edge["logical_path"]):016x}' for edge in edges.values()):
        raise ValueError('Expected the exact footwear descriptor owners from the earlier proof')
    if archive_members(image, stamp[0], direct, budget) != direct:
        raise ValueError('Exact footwear descriptor directory ownership changed')
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        if not 0 < archive.packs[fnv(pack)][1] <= PACK_CAP:
            raise ValueError('Footwear closure pack exceeds cap')
        traces = {run: archive_reads(run, archive.end - archive.start) for run in RUNS} if native else {}
        lods, queries = {}, {}
        for role, edge in edges.items():
            logical = edge['logical_path']
            meta, payload = read_descriptor(archive, logical, pack, traces)
            if role == 'material':
                info, texture_queries = material_description(payload, logical, budget)
                material = meta | info
                queries.update(texture_queries)
            else:
                info = lower_mesh(payload, names, first_map, first_attrs, budget)
                lods[role] = meta | info
                literal = info['buffer_literal']
                queries[literal] = sorted({literal, str(PurePosixPath(logical).with_name(literal))})
        owners = owner_edges(image, stamp[0], queries, budget)
        for row in lods.values():
            owner = owners[row['buffer_literal']]
            row['buffer_directory_link'] = owner
            if owner.get('owner_pack') == pack:
                entry, _ = archive.member(pack, int(owner['member_hash'], 16), decode=False)
                if not entry:
                    raise ValueError('Owned lower-Lod buffer member missing from its source pack')
                row['buffer_member_metadata'] = entry
        material['texture_directory_links'] = [owners[literal] for literal in sorted(texture_queries)]
        if set(archive.opened) != {pack}:
            raise ValueError('Unexpected footwear dependency pack payload was opened')
    if source_stamp(image) != stamp:
        raise ValueError('Footwear resource image changed')
    return {'model_link': known['model'], 'material': material, 'lower_lods': lods}


def main():
    ArgumentParser(description=__doc__).parse_args()
    inputs = receipt(INPUT / 'input-receipt.json')
    if not all(inputs.get(key) is True for key in ('both_inputs_ready', 'source_files_unchanged', 'offline')):
        raise ValueError('Expected current offline inputs')
    stage = receipt(ingredient(NAME) / 'receipt.json')
    if stage['kind'] != KIND or stage['sources_unchanged'] is not True or len(stage['files']) != 2:
        raise ValueError('Expected exact staged first footwear LOD remap receipt')
    binding, skin, lanes = (receipt(INPUT / file) for file in PROOFS[1:])
    ids = verified_map(binding, skin, lanes)
    if (stage['first_lod_joint_id_remap']['joint_ids_by_violet_id'] != {str(k): v for k, v in ids.items()}
            or not all(row['complete_readback'] is True for row in stage['files'])):
        raise ValueError('Expected the exact first footwear LOD stage readback')
    names = tuple(ordered_skeleton(binding['titles'][t]['skeleton'], EXPECTED[t]['skeleton_order'][0])
                  for t in ('violet', 'za'))
    first_attrs = skin['titles']['violet']['declared_attributes']
    budget = _Budget()
    budget.deadline = monotonic() + 17
    known = stage['known_footwear_model_links']
    result = {title: audit(INPUT / path, known[title], names, ids, first_attrs, native=title == 'za', budget=budget)
              for title, path in (('za', 'za/romfs.bin'), ('violet', 'violet/extracted/v400/romfs/romfs.bin'))}
    native_names = {row['name'] for row in result['za']['material']['materials']}
    for row in result['violet']['lower_lods'].values():
        row['part_names_absent_from_native_material_table'] = sorted(set(row['material_part_names']) - native_names)
    report = {'titles': result, 'source_unchanged': True, 'texture_payloads_decoded': 0,
              'lower_lod_vertex_buffers_decoded': 0, 'native_shader_data_changed': False,
              'lower_lod_remap_or_live_material_compatibility_verified': False}
    with (INPUT / 'story-avatar-footwear-closure-01.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'lower_lod_layouts': {role: item['layout_status'] for role, item in
                                          result['violet']['lower_lods'].items()},
                      'unique_texture_owners': {t: sum(row['status'] == 'unique_directory_owner' for row in side[
                          'material']['texture_directory_links']) for t, side in result.items()}}), flush=True)


if __name__ == '__main__':
    main()
