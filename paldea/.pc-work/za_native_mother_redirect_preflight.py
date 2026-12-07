"""Compare the verified Mother renderer and native actor descriptors without staging a redirect."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import PurePosixPath
from posixpath import join, normpath
from time import monotonic

from probe_world_resources import _Budget, _Reader, fnv, index_romfs
from story_avatar_binding_probe import skeleton_names
from story_avatar_model_probe import descriptor_refs
from violet_mother_model_closure import MATERIAL, RIG, material_links
from violet_mother_model_paths import FOLDER, verified_json
from violet_mother_render_stage import CLOSURE_SHA, FILE_COUNT, MODEL, NAME, stage_inventory
from violet_retained_field_owners import bounded
from violet_scene_dependencies import Archive, archive_members
from violet_scene_house_material_stage import read_text_field
from violet_scene_room_family import read_member
from violet_scene_stage import asset_path, source_stamp
from violet_scene_station_assets import LAYER
from za_native_hotel_actor_member import MODEL_CHOICES, MODEL_PACK
from za_native_hotel_actor_spawner_join import ACTOR_REPORT, ACTOR_SHA
from za_native_hotel_pose import pointer_view, storage_widths
from za_native_lechonk_personal import exact_report
from za_native_scene_delivery import QA, ingredient
from za_native_station_asset_identity import member_coverage
from za_native_station_threshold_trace import read_history
from za_native_trace_packs import INPUT, PACK_ARCHIVE, trace_rows


TARGET = MODEL_CHOICES[0]
TARGET_FOLDER = PurePosixPath(TARGET).parent.as_posix()
SOURCE_SHARE = '../../share/'
SHARED_PREFIX = '../../mom46/'
SHARED_ROOT = 'ik_chara/mom46/'
MODEL_SPAN = (2_699_768_880, 2_326_432)
STAGE_SHA = '4a242a1b7e154ab2afdcf7b1117163e52b2242099183c4ce1b248c8305f4e824'
STOCK = 'hotel-stock-npc-root46-01'
STOCK_TRACE_SHA = '4eed68b134e715d8d3bd8c8f15d67affd3373b401848f01c9aa046da7f53ae7e'
ROOM_LAYERS = {'hotel-bedroom-model-npc-01': ('violet-station-assets',),
               'hotel-bedroom-floor-talk-01': ('violet-station-assets', 'za-scene-identity')}
LIMIT = 64 * 1024


def stage_rows():
    closure = verified_json('violet-native-mother-model-closure-01.json', CLOSURE_SHA)
    expected, _ = stage_inventory(closure)
    root = ingredient(NAME)
    raw, _ = bounded(root / 'receipt.json', 64 * 1024)
    meta = json.loads(raw)
    rows = {row['logical_path']: row for row in meta['files']}
    if (sha256(raw).hexdigest() != STAGE_SHA or meta['original_root_path'] != MODEL
            or meta['accepted_closure_receipt_sha256'] != CLOSURE_SHA or len(meta['files']) != FILE_COUNT
            or rows.keys() != expected.keys()
            or any(row['relative_file'] != (LAYER / path).as_posix() or row['complete_readback'] is not True
                   or row['source_pack'] != expected[path]['owner'] for path, row in rows.items())):
        raise ValueError('Expected the exact 42-file staged Mother render witness')
    return root, rows, closure


def staged_descriptor(root, rows, path):
    row = rows[path]
    payload, _ = bounded(root / row['relative_file'], LIMIT)
    if (len(payload), sha256(payload).hexdigest()) != (row['size'], row['sha256']):
        raise ValueError('A scoped descriptor no longer matches the exact stage digest')
    return payload


def prospective_paths(rows, links):
    textures = {path for path in rows if path.endswith('.bntx')}
    if len(links) != 33 or {row['logical_path'] for row in links} != textures:
        raise ValueError('Expected all 33 exact texture dependency links')
    aliases = {path: (TARGET if path == MODEL else f'{TARGET_FOLDER}/{PurePosixPath(path).name}')
               for path in rows if str(PurePosixPath(path).parent) == FOLDER}
    shared = {}
    for row in links:
        source, literal = row['logical_path'], row['literal']
        if literal.startswith(SOURCE_SHARE):
            tail = literal[len(SOURCE_SHARE):]
            rewritten = SHARED_PREFIX + tail
            path = normpath(join(TARGET_FOLDER, rewritten))
            if (source != 'chara/share/' + tail or path != SHARED_ROOT + tail or len(rewritten) != len(literal)
                    or source in aliases or literal in shared):
                raise ValueError('A shared texture failed its exact relative scope or same-width prefix check')
            aliases[source] = path
            shared[literal] = rewritten
        elif aliases.get(source) != f'{TARGET_FOLDER}/{literal}':
            raise ValueError('A same-folder texture no longer resolves inside the new actor folder')
    proposed = set(aliases.values())
    if (aliases.keys() != rows.keys() or len(shared) != 19 or len(proposed) != FILE_COUNT
            or len({path.casefold() for path in proposed}) != FILE_COUNT or len(set(map(fnv, proposed))) != FILE_COUNT
            or any(asset_path(path) != path for path in proposed)):
        raise ValueError('The exact one-root and 41 dependency alias closure did not remain injective')
    return aliases, shared


def room_collisions(outputs):
    result = {}
    for label, layers in ROOM_LAYERS.items():
        scene = QA / label
        raw, _ = bounded(scene / 'receipt.json', 16 * 1024)
        status = json.loads(raw)
        if not all(status[key] is True for key in ('known_host_and_game_library', 'game_render_series_complete')):
            raise ValueError('Expected a completed retained native room control')
        paths = [scene / 'data' / 'mods' / layer / 'romfs' for layer in layers]
        if any(not root.is_dir() or root.resolve(strict=True) != root for root in paths):
            raise ValueError('Expected the original private mounted room layers')
        result[label] = sum(any((root / path).exists() for root in paths) for path in outputs)
    return result


def material_cells(payload, material, shared, budget):
    return len(material_cell_offsets(payload, material, shared, budget))


def material_cell_offsets(payload, material, shared, budget):
    literal_rows = material_links(payload, budget)
    if (literal_rows['typed_texture_bindings'] != material['typed_texture_bindings']
            or literal_rows['remaining_binding_refusals']):
        raise ValueError('Expected the exact proved Mother texture binding fields')
    root = _Reader(memoryview(payload), budget).root
    materials = root.vector(1, 32, required=True)
    offsets = {}
    for row in literal_rows['typed_texture_bindings']:
        literal = row['literal']
        if literal not in shared:
            continue
        owner = root.reader.table(materials[row['material_ordinal']])
        binding_at = owner.vector(2, 32, required=True)[row['binding_ordinal']]
        _, target, text = read_text_field(root.reader.table(binding_at), row['slot'])
        if text != literal.encode('ascii') or offsets.setdefault(target, literal) != literal:
            raise ValueError('A rooted texture string cell changed or became ambiguous')
    spans = sorted((at + 4, at + 4 + len(literal)) for at, literal in offsets.items())
    if set(offsets.values()) != shared.keys() or any(a_end > b_start for (_, a_end), (b_start, _) in zip(spans, spans[1:])):
        raise ValueError('The shared texture strings were not distinct and fully witnessed')
    return offsets


def joint_summary(before, after, budget):
    def table_map(payload):
        data = skeleton_names(payload, budget)
        return {(row['root_vector_slot'], row['element_name_slot']): row for row in data['ordered_name_vector_witnesses']}

    native, donor = table_map(before), table_map(after)
    common = []
    for key in sorted(native.keys() & donor.keys()):
        left, right = native[key]['ordered_names'], donor[key]['ordered_names']
        common.append({'vector_and_name_slots': key, 'native_count': len(left), 'donor_count': len(right),
                       'shared_names': len(set(left) & set(right)), 'identical_order': left == right})
    return common


def stock_evidence():
    actor = exact_report(ACTOR_REPORT, ACTOR_SHA)
    row = actor['members']['root_model']
    layout = actor['one_model_layout']
    history = read_history(STOCK)
    raw, _ = bounded(QA / STOCK / 'romfs-reads.log', 96 * 1024)
    expected = (PACK_ARCHIVE.encode('ascii'), *MODEL_SPAN, 18615)
    if (sha256(raw).hexdigest() != STOCK_TRACE_SHA or list(trace_rows(BytesIO(raw))) != history or history[1039] != expected
            or row['logical_path'] != TARGET or row['owner_pack'] != MODEL_PACK or layout['decoded_size'] != 364):
        raise ValueError('Expected the exact previously read native actor model and root-46 owner request')
    return row['archive_member'], layout, [(1040, MODEL_SPAN[0], sum(MODEL_SPAN), 18615)]


def main():
    original, layout, reads = stock_evidence()
    root, rows, closure = stage_rows()
    budget = _Budget()
    budget.deadline = monotonic() + 18
    aliases, shared = prospective_paths(rows, closure['material']['texture_directory_links'])
    cells = material_cells(staged_descriptor(root, rows, MATERIAL), closure['material'], shared, budget)
    donor_rig = staged_descriptor(root, rows, RIG)
    host = INPUT / 'za/romfs.bin'
    stamp = source_stamp(host)
    outputs = set(aliases.values())
    room = room_collisions(outputs)
    names = archive_members(host, stamp[0], set(map(fnv, outputs)), budget)
    loose = {entry['path'].casefold() for entry in index_romfs(host)}
    if names[fnv(TARGET)] != [MODEL_PACK] or TARGET.casefold() in loose:
        raise ValueError('The exact native root redirect sink changed owner')
    collisions = sorted(path for path in outputs - {TARGET} if names[fnv(path)] or path.casefold() in loose)
    with host.open('rb') as stream:
        archive = Archive(host, stream, budget)
        if archive.packs.get(fnv(MODEL_PACK)) != MODEL_SPAN:
            raise ValueError('The exact previously read actor model pack interval changed')
        archive.read_pack(MODEL_PACK, maximum_width=MODEL_SPAN[1])
        info, native, error = read_member(archive, MODEL_PACK, fnv(TARGET), 364)
        if (error or info['decoded_sha256'] != layout['decoded_sha256']
                or any(info[key] != value for key, value in original.items()) or not member_coverage(archive, MODEL_PACK, TARGET, reads)):
            raise ValueError('The previously covered native root did not decode as the exact verified member')
        summary, refs = descriptor_refs(native, TARGET, budget)
        if summary['mesh_reference_count'] != 3 or summary['present_root_slots'] != layout['root_present_slots']:
            raise ValueError('The exact native model layout changed')
        table = _Reader(memoryview(native), budget).root
        slot9, _ = pointer_view(table, 9, storage_widths(table).get(9))
        rig = str(PurePosixPath(TARGET).with_suffix('.trskl'))
        candidates = {path for row in refs for path in row['paths'] if path == rig}
        rig_owner = archive_members(host, stamp[0], [fnv(rig)], budget)[fnv(rig)] if candidates else []
        rig_result = {'status': 'no_exact_main_rig_in_same_observed_owner'}
        if rig_owner == [MODEL_PACK]:
            member, native_rig, error = read_member(archive, MODEL_PACK, fnv(rig), LIMIT)
            if native_rig is not None and member_coverage(archive, MODEL_PACK, rig, reads):
                rig_result = {'status': 'exact_main_rig_reference_and_read_coverage', 'decoded_bytes': len(native_rig),
                              'name_vector_comparison': joint_summary(native_rig, donor_rig, budget)}
            elif error:
                rig_result['status'] = 'exact_main_rig_decode_unresolved'
        if archive.total_read != MODEL_SPAN[1] or len(archive.opened) != 1:
            raise ValueError('The inspection opened another archive payload owner')
    if stamp != source_stamp(host):
        raise ValueError('The original native archive changed')
    print(json.dumps({'native_model_path': TARGET, 'native_root_slot9_candidate_shape': slot9,
                      'native_model_dependency_literals': sorted(row['literal'] for row in refs), 'main_rig': rig_result,
                      'scope': {'exact_root_sink': 1, 'new_local_dependencies': 22, 'new_private_shared_textures': len(shared),
                                'typed_shared_texture_cells': cells, 'native_or_loose_dependency_collisions': len(collisions),
                                'proposed_texture_namespace': SHARED_ROOT},
                      'observed_room_layer_collisions': room, 'writes': 0,
                      'native_actor_skinning_or_motion_compatibility_verified': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
