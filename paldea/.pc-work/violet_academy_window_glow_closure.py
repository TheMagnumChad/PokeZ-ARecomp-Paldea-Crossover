"""Prepare the original Academy window-glow renderer for a private model-only mount."""

from pathlib import PurePosixPath
import re
from time import monotonic

from violet_academy_window_glow_source import (
    COMPONENTS, FOLDER, GLOW, IMAGE, MATERIAL, MESH, MODEL_SPAN, PACK, SCENE_PATH, SIBLING, TEXTURE, TRANSITION,
    admitted, bntx_info, local_path, material_projection, reviewed_pair, verify_academy_source_index,
)
from violet_scene_academy_reception_closure import BASE_CORE, PREFIX, alias_inventory, rig_shape
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv, literal_paths, model_mesh_refs
from violet_scene_enrollment_attribution import require
from violet_scene_house_material_stage import read_text_field
from violet_scene_stage import asset_path, source_stamp
from za_native_hotel_saved_pose_compare import released_report


SOURCE_JOB = 'paldea-violet-academy-window-glow-source-03'
SOURCE_SHA = '146a92aeabcfe3d0d7dfcace33d346e87dda066c9d51de3fc5d6a89e427fbb5d'
MODEL_ALIAS = PREFIX + 'awglow.trmdl'
RIG = str(PurePosixPath(TRANSITION).with_suffix('.trskl'))
ANIMATION = str(PurePosixPath(TRANSITION).with_suffix('.tracn'))
WEATHER_LISTENER = 'script/source/main/env/bg/BgWeatherListener.hx'
NORMAL = GLOW + '_nrm.bntx'
ALBEDO_PATH, NORMAL_PATH = (f'{FOLDER}/{name}' for name in (TEXTURE, NORMAL))
BINDINGS = [
    dict(material_ordinal=0, material=GLOW, binding_ordinal=0, role='BaseColorMap', slot=1, literal=TEXTURE),
    dict(material_ordinal=0, material=GLOW, binding_ordinal=1, role='NormalMap', slot=1, literal=NORMAL),
]
CAPS = {'.trmdl': 300, '.trmsh': 5524, '.trmtr': 2640, '.trskl': 128 << 10, '.bntx': 4 << 20, '.trmbf': 4 << 20}


def authority():
    report = released_report(SOURCE_JOB, SOURCE_SHA)
    mesh, model, material, albedo = report['mesh'], report['model'], report['material'], report['texture'][ALBEDO_PATH]
    expected_siblings = {
        COMPONENTS[0]: (232, {'0': ANIMATION}),
        COMPONENTS[1]: (44, {}),
        COMPONENTS[2]: (152, {'0': WEATHER_LISTENER}),
    }
    require(report['kind'] == 'violet_academy_exact_window_glow_source' and report['asset_bytes_written'] == 0
            and report['original_pose_preserved'] is True and report['scene_siblings_agree'] is True
            and set(report['scene_siblings']) == {SCENE_PATH, SIBLING}
            and all({kind: (entry['payload_bytes'], entry['direct_resource_literals']) for kind, entry in scene.items()
                     if entry['typed_nested_root'] is True} == expected_siblings for scene in report['scene_siblings'].values())
            and report['other_model_resource_literals'] == [PurePosixPath(RIG).name]
            and material['typed_texture_bindings'] == BINDINGS and material['material_texture_inventory_complete'] is True
            and (mesh['logical_path'], mesh['part_projection'], mesh['stock_read_ordinal']) ==
            (MESH, 'withheld_existing_parser_shape', 1187)
            and albedo['logical_path'] == ALBEDO_PATH and albedo['stock_read_ordinal'] == 1194,
            'academy_glow_closure_source_receipt_changed')
    return {TRANSITION: model, MESH: mesh, MATERIAL: material, ALBEDO_PATH: albedo}


def mesh_buffer(body, budget):
    root = _Reader(memoryview(body), budget).root
    literal = read_text_field(root, 2)[2].decode('ascii')
    require(literal == PurePosixPath(literal).name and literal_paths(body, budget) == {literal},
            'academy_glow_buffer_reference_not_exact_relative')
    return local_path(literal, '.trmbf')


def model_dependencies(body, budget):
    count, mesh = model_mesh_refs(body, TRANSITION)
    expected = {PurePosixPath(path).name for path in (MESH, MATERIAL, RIG)}
    require(count == 1 and set(mesh) == {PurePosixPath(MESH).name} and literal_paths(body, budget) == expected,
            'academy_glow_model_relative_renderer_links_changed')


def read_files(archive, size, reads, pins, budget):
    files, graph = {}, {TRANSITION: [MESH, MATERIAL, RIG], MATERIAL: [ALBEDO_PATH, NORMAL_PATH]}
    slot = (TRANSITION, MESH, MATERIAL, RIG, ALBEDO_PATH, NORMAL_PATH)
    lookup = archive_members(IMAGE, size, {fnv(path) for path in slot}, budget)

    def collect(path, owners):
        candidates = owners[fnv(path)]
        require(len(candidates) == 1, 'academy_glow_closure_unique_directory_owner_missing')
        owner, = candidates
        span = archive.packs[fnv(owner)]
        read = reads.get(span)
        pin = pins.get(path)
        require(read and span[1] <= 8 << 20 and (owner in archive.opened or len(archive.opened) < 4)
                and (path not in (TRANSITION, MESH, MATERIAL) or (owner, span, read[0]) == (PACK, MODEL_SPAN, 1187))
                and (pin is None or (owner == pin['pack'] and read[0] == pin.get('stock_read_ordinal', 1187))),
                'academy_glow_closure_whole_stock_owner_not_verified')
        archive.read_pack(owner, maximum_width=8 << 20)
        require(archive.total_read <= 24 << 20, 'academy_glow_closure_aggregate_pack_bound')
        record, body = admitted(archive, owner, path, CAPS[PurePosixPath(path).suffix], read)
        require(pin is None or all(pin.get(key) == value for key, value in record.items()),
                'academy_glow_closure_known_member_digest_or_extent_changed')
        files[path] = (body, dict(record, native_owner_ordinal=read[0]))
        return body

    require(len(lookup) == len(slot), 'academy_glow_closure_initial_key_collision')
    model_dependencies(collect(TRANSITION, lookup), budget)
    buffer = mesh_buffer(collect(MESH, lookup), budget)
    graph[MESH] = [buffer]
    projected = material_projection(collect(MATERIAL, lookup), pins[MATERIAL]['decoded_sha256'], budget)
    require(projected['typed_texture_bindings'] == BINDINGS and projected['material_texture_inventory_complete'],
            'academy_glow_closure_exact_texture_roles_changed')
    rig = rig_shape(collect(RIG, lookup), budget)
    for path in (ALBEDO_PATH, NORMAL_PATH):
        descriptor = bntx_info(collect(path, lookup))
        if path == ALBEDO_PATH:
            require(descriptor == pins[path]['bntx'], 'academy_glow_closure_albedo_header_changed')
    require(fnv(buffer) not in lookup, 'academy_glow_closure_buffer_key_collision')
    collect(buffer, archive_members(IMAGE, size, {fnv(buffer)}, budget))
    require(len(files) == 7 and sum(len(body) for body, _ in files.values()) <= 13 << 20,
            'academy_glow_closure_file_or_decode_bound')
    return files, graph, rig


def mount_aliases(existing, files):
    model = files[TRANSITION]
    alias_model = f'{FOLDER}/{PurePosixPath(MODEL_ALIAS).name}'
    staged = {path: pair for path, pair in files.items() if path != TRANSITION}
    require(alias_model not in staged, 'academy_glow_closure_model_alias_collision')
    staged[alias_model] = model
    aliases, rows, conflicts = alias_inventory(existing, staged)
    for row in rows:
        asset_path(row['logical_path'])
        if row['logical_path'] == MODEL_ALIAS:
            row['original_path'] = TRANSITION
    return aliases, rows, conflicts


def window_assets(existing):
    """Return seven exact renderer files as byte aliases plus bounded source proof."""
    pins = authority()
    require(BASE_CORE <= existing.keys(), 'academy_glow_closure_existing_main_renderer_missing')
    _, _, _, entered, (_, _, visible) = reviewed_pair()
    reads = {}
    for ordinal, (_, at, width, millis) in enumerate(entered, 1):
        if millis <= visible:
            reads.setdefault((at, width), (ordinal, at, width, millis))
    verify_academy_source_index()
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 19
    proof = dict(source_receipt_sha256=SOURCE_SHA, model_alias=MODEL_ALIAS,
                 original_model_node_path=[1, 0], original_parent_srt=[[1., 1., 1.], [0., 0., 0.], [0., 0., 0.]],
                 original_animation_reference=ANIMATION, original_weather_listener_reference=WEATHER_LISTENER,
                 original_animation_activation_verified=False, asset_bytes_written=0)
    try:
        with IMAGE.open('rb') as stream:
            files, graph, rig = read_files(Archive(IMAGE, stream, budget), stamp[0], reads, pins, budget)
        aliases, rows, conflicts = mount_aliases(existing, files)
    except (KeyError, ValueError) as error:
        require(source_stamp(IMAGE) == stamp, 'academy_glow_closure_original_source_changed')
        code = str(error)
        return {}, dict(proof, status='exact_renderer_closure_withheld', complete_renderer_closure=False,
                        reason=code if re.fullmatch('[a-z0-9_]{5,120}', code) else type(error).__name__)
    require(source_stamp(IMAGE) == stamp, 'academy_glow_closure_original_source_changed')
    return aliases, dict(proof, status='existing_alias_conflict' if conflicts else 'ready',
                         complete_renderer_closure=not conflicts, existing_conflicts=conflicts, files=rows,
                         dependencies=graph, rig=rig, original_payload_bytes_preserved=True)
