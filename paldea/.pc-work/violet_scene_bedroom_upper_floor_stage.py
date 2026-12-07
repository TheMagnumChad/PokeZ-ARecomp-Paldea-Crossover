"""Convert the exact bedroom upper floor into the tested native Z-A collider format."""

from hashlib import sha256
from argparse import ArgumentParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from violet_scene_academy_floor_stage import CAPACITY, exact_grid_subdivision
from violet_scene_academy_hotel_stage import STOCK_COLLIDER
from violet_scene_bedroom_collision_probe import DATA, inspect_source
from violet_scene_collision_convert import encode_gate_mesh, item, normal, validate_gate_proof
from violet_scene_collision_tags import NATIVE, staged_collision
from violet_scene_house_collision_stage import FACE_ITEM, GATE_PATH, GATE_SHA, verify_encoded_surfaces
from violet_scene_station_assets import BEDROOM_CALIBRATION_INGREDIENT, BEDROOM_RAISED_CALIBRATION_INGREDIENT, LAYER, receipt, write_files
from za_native_scene_delivery import ingredient


NAME = 'violet-bedroom-upper-floor-01'
GEOMETRY = 'violet-native-bedroom-collider-geometry-01.json'
GEOMETRY_SHA = 'bac025371bddd2ed28a174524cfdd9ac3c3a4a73bb916f5cf7eda53c59d7e83a'
HEIGHT = 4.25
CALIBRATIONS = {BEDROOM_CALIBRATION_INGREDIENT: (0.0, HEIGHT), BEDROOM_RAISED_CALIBRATION_INGREDIENT: (HEIGHT,)}


def read_upper_floor():
    raw = (DATA / GEOMETRY).read_bytes()
    if sha256(raw).hexdigest() != GEOMETRY_SHA:
        raise ValueError('Use the admitted bedroom floor evidence.')
    selected = []

    def select(part, planes, tolerance, mixed):
        if part['ordinal'] != 1:
            return
        matches = mixed['packed_first']['mapping_dependent_bounds']['independent_one_to_one_aabb_matches']
        if matches != part['counts'][2]:
            raise ValueError('The bedroom upper section no longer matches its independent packed bounds.')
        for ordinal, height, points in planes:
            if height == HEIGHT:
                if any(abs(point[1] - HEIGHT) > tolerance[1] for point in points):
                    raise ValueError('The selected bedroom face exceeds its source quantization tolerance.')
                selected.append((part['starts'][2] + ordinal, tuple((x, HEIGHT, z) for x, _, z in points)))

    proved = inspect_source(select)
    if json.loads(json.dumps(proved)) != json.loads(raw) or len(selected) != 14:
        raise ValueError('The exact 14 upper-floor primitives changed.')
    return proved['source'], selected


def triangulate(selected):
    lookup, triangles = {}, []
    for _, corners in selected:
        face = tuple(lookup.setdefault(point, len(lookup)) for point in corners)
        if len(face) not in (3, 4) or len(set(face)) != len(face):
            raise ValueError('The upper-floor polygon is invalid.')
        triangles.append(face[:3])
        if len(face) == 4:
            triangles.append((face[0], face[2], face[3]))
    return list(lookup), triangles


def encode_floor(points, original):
    encoded, references, faces, bisections = exact_grid_subdivision(points, original)
    file_row, payload, proof = encode_floor_primitives(encoded, references, faces, bisections)
    return file_row, payload, {'source_triangles': len(original), 'source_vertices': len(points), **proof}


def encode_floor_primitives(encoded, references, faces, bisections):
    native_meta, _, native = staged_collision(NATIVE)
    control = native_meta['native_collision_control']
    types = receipt(DATA / 'violet-collision-item-types-01.json')['za_native']
    proof = receipt(DATA / 'violet-native-collision-quantization-01.json')
    if ((sha256(native).hexdigest(), control['native_sha256'], types['sha256'], proof['sha256']) != (GATE_SHA,) * 4
            or control['native_source_path'] != GATE_PATH):
        raise ValueError('The verified native collider template changed.')
    validate_gate_proof(proof)
    rows = types['resolved_item_records']
    if item(rows, FACE_ITEM)[1] != CAPACITY or sorted(row['count'] for row in rows if row['type_name'] == 'hkUint8') != [10, 410]:
        raise ValueError('The native template allocation changed.')
    payload, nodes = encode_gate_mesh(native, rows, proof, encoded, faces)
    verification = verify_encoded_surfaces(payload, rows, references, faces, bisections)
    file_row = {'logical_path': STOCK_COLLIDER, 'relative_file': (LAYER / STOCK_COLLIDER).as_posix(),
                'size': len(payload), 'sha256': sha256(payload).hexdigest()}
    return file_row, payload, {'native_vertices': len(encoded), 'native_checked_bvh_nodes': nodes,
                               'native_validation': verification}


def write_stage(output, file_row, payload, manifest):
    if output.exists():
        raise ValueError('The private bedroom collider ingredient already exists.')
    with TemporaryDirectory(dir=output.parent, prefix=f'.{output.name}-') as directory:
        temporary = Path(directory)
        if temporary.parent != output.parent or temporary.resolve(strict=True) != temporary:
            raise ValueError('Expected a private direct staging directory.')
        write_files(temporary, [(file_row, payload)])
        with (temporary / 'receipt.json').open('x', encoding='utf-8') as file:
            json.dump(manifest, file, indent=2, allow_nan=False)
            file.write('\n')
        temporary.rename(output)


def stage():
    output = ingredient(NAME)
    source, selected = read_upper_floor()
    points, original = triangulate(selected)
    file_row, payload, proof = encode_floor(points, original)
    spawn_face = max(original, key=lambda face: normal(*(points[index] for index in face))[1])
    spawn = [round(sum(points[index][axis] for index in spawn_face) / 3, 5) for axis in range(3)]
    manifest = {'kind': 'violet_bedroom_upper_floor', 'files': [file_row], 'source': source,
                'source_geometry_sha256': GEOMETRY_SHA, 'source_floor_face_ordinals': [ordinal for ordinal, _ in selected],
                **proof, 'floor_y': HEIGHT, 'largest_triangle_centroid': spawn,
                'native_template_sha256': GATE_SHA, 'native_contact_verified': False}
    write_stage(output, file_row, payload, manifest)
    print(json.dumps({'ingredient': NAME, 'source_faces': len(selected), 'native_faces': CAPACITY,
                      'source_floor_centroid': spawn, 'native_contact_verified': False}))


def stage_calibration(name):
    heights = CALIBRATIONS[name]
    planes = [(ordinal, ((-24, height, -24), (-24, height, 24), (24, height, 24), (24, height, -24)))
              for ordinal, height in enumerate(heights)]
    points, faces = triangulate(planes)
    file_row, payload, proof = encode_floor(points, faces)
    manifest = {'kind': 'violet_bedroom_entry_calibration', 'files': [file_row], 'test_heights': heights,
                **proof, 'native_template_sha256': GATE_SHA, 'native_contact_verified': False}
    output = ingredient(name)
    write_stage(output, file_row, payload, manifest)
    print(json.dumps({'ingredient': output.name, 'synthetic_heights': heights, 'native_faces': CAPACITY}))


def mount_trial(root, data, *, ground_seam=False):
    from violet_scene_bedroom_hotel_stage import mount_bedroom
    from violet_scene_station_assets import (BEDROOM_LARGE_SECTION_INGREDIENT, BEDROOM_MODEL_INGREDIENT,
                                             BEDROOM_STAIR_ROUTE_INGREDIENT, checked_payloads)
    from za_native_bedroom_door_stage import (ALIGNED, DRAW_LOG_SHA, FLOOR_RECEIPT_SHA, GROUND_SEAM,
                                             GROUND_SEAM_FACES, NAME as DOOR, STAIR_HEAD, source_floor)
    from za_native_scene_delivery import prepared

    large = root.name == BEDROOM_LARGE_SECTION_INGREDIENT
    stair = root.name in (BEDROOM_STAIR_ROUTE_INGREDIENT, STAIR_HEAD) or large
    if (not stair and root.name not in (NAME, ALIGNED, *CALIBRATIONS)) or root != ingredient(root.name):
        raise ValueError('Use the fixed private bedroom floor ingredient.')
    if ground_seam and not large:
        raise ValueError('The ground seam entry requires the full private stair section.')
    floor = source_floor()
    door_ingredient = STAIR_HEAD if root.name == STAIR_HEAD or large else ALIGNED if stair or root.name == ALIGNED else DOOR
    if ground_seam:
        door_ingredient = GROUND_SEAM
    door, relative, payload = prepared(door_ingredient)
    if door.get('floor_receipt_sha256') != FLOOR_RECEIPT_SHA or door.get('edited_byte_width') != 12:
        raise ValueError('The bedroom transition point is not matched to this floor.')
    if door_ingredient != DOOR and door['alignment_candidate']['partial_draw_log_sha256'] != DRAW_LOG_SHA:
        raise ValueError('The revised bedroom point is outside the observed calibration.')
    floor_root = ingredient(NAME)
    if root.name in CALIBRATIONS:
        floor_root = root
        floor = receipt(root / 'receipt.json')
        if (floor['kind'] != 'violet_bedroom_entry_calibration' or tuple(floor['test_heights']) != CALIBRATIONS[root.name]
                or floor['native_validation']['native_triangles_checked'] != CAPACITY
                or [row['logical_path'] for row in floor['files']] != [STOCK_COLLIDER]):
            raise ValueError('The private two-height doorway calibration changed.')
    if stair:
        from violet_scene_bedroom_stair_route_stage import ROUTE, UPPER_ORDINALS, TOPOLOGY_SHA

        floor_root = ingredient(BEDROOM_STAIR_ROUTE_INGREDIENT)
        floor = receipt(floor_root / 'receipt.json')
        if (floor['kind'] != 'violet_bedroom_stair_route' or floor['source_topology_sha256'] != TOPOLOGY_SHA
                or floor['existing_upper_floor_receipt_sha256'] != FLOOR_RECEIPT_SHA
                or floor['source_connected_route'] != list(ROUTE) or floor['source_upstairs_faces'] != list(UPPER_ORDINALS)
                or floor['original_coordinate_basis_preserved'] is not True
                or floor['native_validation']['native_primitives_checked'] != CAPACITY
                or [row['logical_path'] for row in floor['files']] != [STOCK_COLLIDER]):
            raise ValueError('The admitted original bedroom stair route changed.')
        if door_ingredient == STAIR_HEAD and (door['alignment_candidate']['source_topology_sha256'] != TOPOLOGY_SHA
                                               or door['alignment_candidate']['stair_edge'] != list(ROUTE[:2])):
            raise ValueError('The private stair-head entry does not match the admitted route.')
    mount_bedroom(ingredient(BEDROOM_MODEL_INGREDIENT), data)
    if large:
        from violet_scene_bedroom_full_collision_stage import PLAN_SHA, staged_section

        if ground_seam and (door['alignment_candidate']['source_partition_sha256'] != PLAN_SHA
                            or door['alignment_candidate']['ground_seam_faces'] != list(GROUND_SEAM_FACES)):
            raise ValueError('The private ground entrance does not match the admitted collision seam.')
        row, collider = staged_section(1)
        write_files(data, [(dict(row, logical_path=STOCK_COLLIDER), collider)])
    else:
        write_files(data, checked_payloads(floor_root, floor['files'], LAYER))
    target = data / relative
    target.parent.mkdir(parents=True)
    with target.open('xb') as file:
        file.write(payload)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--calibration', action='store_true')
    modes.add_argument('--raised-calibration', action='store_true')
    args = parser.parse_args()
    if args.raised_calibration or args.calibration:
        stage_calibration(BEDROOM_RAISED_CALIBRATION_INGREDIENT if args.raised_calibration else BEDROOM_CALIBRATION_INGREDIENT)
    else:
        stage()
