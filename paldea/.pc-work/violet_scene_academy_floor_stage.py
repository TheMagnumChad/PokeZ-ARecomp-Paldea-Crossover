"""Stage a bounded Academy floor-contact diagnostic beside the accepted Hotel renderer."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_academy_collision_geometry import DATA, DIGEST, geometry, read_exact_geometry, receipt
from violet_scene_academy_collision_simd import floor_faces
from violet_scene_academy_hotel_stage import FILE_COUNT, MODEL, STOCK_COLLIDER, mount_academy
from violet_scene_collision_convert import encode_gate_mesh, item, normal, validate_gate_proof
from violet_scene_collision_tags import NATIVE, staged_collision
from violet_scene_house_collision_stage import (
    FACE_ITEM, GATE_PATH, GATE_SHA, UNITS, grid_edge_point, grid_edge_split, verify_encoded_surfaces,
)
from violet_scene_station_assets import (
    ACADEMY_FLOOR_INGREDIENT as NAME, ACADEMY_MODEL_INGREDIENT, LAYER, checked_payloads, native_delivery, write_files,
)
from za_native_scene_delivery import ingredient


PAIR_CONTROL = 'supplied-hotel-pair-identity-01'
RENDER_RECEIPT_SHA = 'e81a0a2b363418c7278c5b3bec0032f952825f8dc7a1ead6ff9a800b215eee1f'
RENDER_RECEIPT_BYTES = 152473
SOURCE_FACES = {2: (146, 172, 199, 200), 6: (477, 478, 504, 505)}
CAPACITY = 40


def renderer_control():
    root = ingredient(ACADEMY_MODEL_INGREDIENT)
    path = root / 'receipt.json'
    if path.resolve(strict=True) != path or path.stat().st_size != RENDER_RECEIPT_BYTES:
        raise ValueError('academy_floor_render_receipt_extent_changed')
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != RENDER_RECEIPT_SHA:
        raise ValueError('academy_floor_render_receipt_digest_changed')
    manifest = json.loads(raw)
    model, collider, pack = native_delivery(PAIR_CONTROL, PAIR_CONTROL)
    if ((model, collider) != (MODEL, STOCK_COLLIDER) or manifest['native_model'] != {'logical_path': model, 'pack': pack}
            or manifest['stock_collision_owner'] != pack or manifest['stock_collision_path'] != collider
            or len(manifest['files']) != FILE_COUNT or any(row['logical_path'] == collider for row in manifest['files'])):
        raise ValueError('academy_floor_verified_hotel_pair_changed')
    return root, {'model': model, 'collision': collider, 'pack': pack}


def source_slice(data, items, layout, budget, prior):
    witnesses = {row['section']: row for row in prior['shared_only_floor_sections'] if row['section'] in SOURCE_FACES}
    face_vertices = []

    def observe(part, faces, local, shared, _local_tolerance, shared_tolerance):
        ordinal = part['ordinal']
        if ordinal not in SOURCE_FACES:
            return
        prior_row = witnesses[ordinal]
        start = part['starts'][2]
        replay = dict(floor_faces(faces, shared, start, shared_tolerance), section=ordinal)
        if (local or tuple(prior_row['upward_floor_primitive_ordinals']) != SOURCE_FACES[ordinal]
                or replay['upward_floor_projected_triangles'] != 7
                or json.loads(json.dumps(replay)) != prior_row):
            raise ValueError('academy_floor_exact_shared_section_evidence_changed')
        for source_face in SOURCE_FACES[ordinal]:
            a, b, c, d = faces[source_face - start]
            face_vertices.append(tuple(shared[i] for i in ((a, b, c) if c == d else (a, b, c, d))))

    if (witnesses.keys() != SOURCE_FACES.keys() or prior['shared_only_floor_y'] != 0 or not prior['source_unchanged']
            or not witnesses[2]['anchors'][0]['nominal_primitive_ordinals'] or prior['native_contact_verified']):
        raise ValueError('academy_floor_prior_simd_scope_changed')
    geometry(data, items, layout, budget, observe=observe)
    if len(face_vertices) != 8:
        raise ValueError('academy_floor_selected_face_count_changed')
    return {'_faces': face_vertices}


def triangulate(polygons):
    indices, vertices, triangles = {}, [], []
    for points in polygons:
        for point in points:
            if point not in indices:
                indices[point] = len(vertices)
                vertices.append(point)
        face = tuple(indices[point] for point in points)
        if len(face) not in (3, 4) or len(set(face)) != len(face):
            raise ValueError('academy_floor_unexpected_primitive_corners')
        triangles.append(face[:3])
        if len(face) == 4:
            triangles.append((face[0], face[2], face[3]))
    if len(polygons) != 8 or len(triangles) != 14 or len({point[1] for point in vertices}) != 1:
        raise ValueError('academy_floor_selected_planar_cut_changed')
    return vertices, triangles


def exact_grid_subdivision(vertices, original):
    references = list(vertices)
    grid = [tuple(round(value * UNITS) for value in point) for point in vertices]
    triangles = list(enumerate(original))
    bisections = []
    before = [normal(*(grid[index] for index in row))[1] for row in original]
    if any(area <= 0 for area in before):
        raise ValueError('academy_floor_original_quantized_triangle_invalid')
    while len(triangles) < CAPACITY:
        choices = [(ordinal, grid_edge_split(grid, face)) for ordinal, (_, face) in enumerate(triangles)]
        best = max(((ordinal, split) for ordinal, split in choices if split is not None),
                   key=lambda row: row[1][0], default=None)
        if best is None:
            raise ValueError('academy_floor_exact_grid_subdivision_capacity_refused')
        ordinal, split = best
        _, start, end, tip, _, _ = split
        parent, _ = triangles[ordinal]
        reference, midpoint = grid_edge_point(references, grid, split)
        middle = len(grid)
        references.append(reference)
        grid.append(midpoint)
        bisections.append((start, end, middle))
        triangles[ordinal:ordinal + 1] = [(parent, (start, middle, tip)), (parent, (middle, end, tip))]
    after = Counter()
    encoded_faces = []
    for parent, (a, b, c) in triangles:
        area = normal(grid[a], grid[b], grid[c])[1]
        if area <= 0:
            raise ValueError('academy_floor_subdivision_reversed_or_collapsed')
        after[parent] += area
        encoded_faces.append((a, b, c, c))
    if [after[index] for index in range(len(original))] != before or len(grid) > 68:
        raise ValueError('academy_floor_subdivision_changed_projected_surface')
    return [tuple(value / UNITS for value in point) for point in grid], references, encoded_faces, bisections


def mount_floor(root, data):
    if root != ingredient(NAME):
        raise ValueError('academy_floor_wrong_ingredient')
    render, pair = renderer_control()
    manifest = receipt(root / 'receipt.json')
    conversion = manifest['collision_conversion']
    row, = manifest['files']
    if (manifest['kind'] != 'violet_academy_floor_companion' or manifest['native_pair'] != pair
            or manifest['renderer_ingredient'] != ACADEMY_MODEL_INGREDIENT or manifest['renderer_receipt_sha256'] != RENDER_RECEIPT_SHA
            or manifest['native_control'] != PAIR_CONTROL or manifest['native_scene_owner_replaced'] is not False
            or row['logical_path'] != STOCK_COLLIDER or conversion['source']['decoded_sha256'] != DIGEST
            or conversion['source_face_ordinals'] != {str(key): list(value) for key, value in SOURCE_FACES.items()}
            or conversion['native_triangles_checked'] != CAPACITY or conversion['native_template_sha256'] != GATE_SHA
            or conversion['floor_slice_only'] is not True or conversion['converted_sha256'] != row['sha256']):
        raise ValueError('academy_floor_companion_manifest_refused')
    payloads = checked_payloads(root, [row], LAYER)
    mount_academy(render, data)
    write_files(data, payloads)


def stage():
    output = ingredient(NAME)
    if output.exists():
        raise ValueError('academy_floor_ingredient_already_exists')
    _, pair = renderer_control()
    prior = receipt(DATA / 'violet-academy-lobby-collision-simd-01.json')
    source = read_exact_geometry(lambda data, items, layout, budget: source_slice(data, items, layout, budget, prior))
    if source['source'] != prior['source']:
        raise ValueError('academy_floor_collider_source_receipt_changed')
    vertices, original = triangulate(source.pop('_faces'))
    encoded, references, faces, bisections = exact_grid_subdivision(vertices, original)
    native_meta, _, native = staged_collision(NATIVE)
    control = native_meta['native_collision_control']
    types = receipt(DATA / 'violet-collision-item-types-01.json')['za_native']
    proof = receipt(DATA / 'violet-native-collision-quantization-01.json')
    if (sha256(native).hexdigest(), control['native_sha256'], types['sha256'], proof['sha256']) != (GATE_SHA,) * 4 or (
            control['native_source_path'] != GATE_PATH):
        raise ValueError('academy_floor_exact_native_gate_template_changed')
    validate_gate_proof(proof)
    rows = types['resolved_item_records']
    if item(rows, FACE_ITEM)[1] != CAPACITY or sorted(row['count'] for row in rows if row['type_name'] == 'hkUint8') != [10, 410]:
        raise ValueError('academy_floor_exact_native_template_capacity_changed')
    payload, node_count = encode_gate_mesh(native, rows, proof, encoded, faces)
    verification = verify_encoded_surfaces(payload, rows, references, faces, bisections)
    digest = sha256(payload).hexdigest()
    conversion = dict(verification, source_face_ordinals=SOURCE_FACES, source=source['source'], source_triangles=len(original),
                      source_vertices=len(vertices), converted_vertices=len(encoded), checked_bvh_nodes=node_count,
                      native_template_sha256=GATE_SHA, converted_sha256=digest, floor_slice_only=True,
                      preserved_quantized_triangle_areas=True, native_load_verified=False, physical_contact_verified=False)
    file_row = {'logical_path': STOCK_COLLIDER, 'relative_file': (LAYER / STOCK_COLLIDER).as_posix(),
                'size': len(payload), 'sha256': digest}
    manifest = {'kind': 'violet_academy_floor_companion', 'renderer_ingredient': ACADEMY_MODEL_INGREDIENT,
                'renderer_receipt_sha256': RENDER_RECEIPT_SHA, 'native_pair': pair, 'native_control': PAIR_CONTROL,
                'native_scene_owner_replaced': False, 'files': [file_row], 'collision_conversion': conversion}
    with TemporaryDirectory(dir=output.parent, prefix=f'.{NAME}-') as scratch:
        temporary = Path(scratch)
        if temporary.parent != output.parent or temporary.resolve(strict=True) != temporary:
            raise ValueError('academy_floor_private_scratch_path_refused')
        write_files(temporary, [(file_row, payload)])
        with (temporary / 'receipt.json').open('x', encoding='utf-8') as out:
            json.dump(manifest, out, indent=2, allow_nan=False)
            out.write('\n')
        temporary.rename(output)
    print(json.dumps({'ingredient': NAME, 'source_floor_primitives': 8, 'source_triangles': len(original),
                      'native_triangles': len(faces), 'renderer_files': FILE_COUNT, 'native_contact_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        stage()
    except (OSError, KeyError, ValueError, TypeError, AssertionError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'academy_floor_stage_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
