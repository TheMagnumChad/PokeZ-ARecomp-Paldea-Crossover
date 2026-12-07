"""Encode the admitted three-section Violet bedroom plan for private native QA."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from violet_scene_bedroom_collision_partition import DATA, REPORT
from violet_scene_station_assets import receipt
from za_native_gate_building_capacity import building_counts, load_typed_building
from za_native_gate_building_geometry import verify_geometry, write_geometry
from za_native_scene_delivery import ingredient


NAME = 'violet-bedroom-full-collision-01'
PLAN_SHA = 'c626328aced52acd1204c6d3f2b30c40ae20d5d3f69eb1f3a646986b5eac8745'
PLAN_BYTES = 45016


def staged_section(ordinal):
    root = ingredient(NAME)
    report = receipt(root / 'receipt.json')
    if (ordinal not in (0, 1, 2) or report['kind'] != 'violet_bedroom_full_collision_geometry'
            or report['plan_sha256'] != PLAN_SHA or report['source_faces'] != 245
            or report['verified_partition_seams'] != 33 or len(report['files']) != 3):
        raise ValueError('Use the admitted full bedroom collision stage.')
    row = report['files'][ordinal]
    name = f'bedroom-section-{ordinal}.trcol'
    path = root / name
    if (row['staged_filename'] != name or row['source_section'] != ordinal or row['verified_geometric_primitives'] != 128
            or path.resolve(strict=True) != path or path.stat().st_size != row['size'] or row['size'] != 6588):
        raise ValueError('The private native bedroom collider section metadata changed.')
    payload = path.read_bytes()
    if len(payload) != row['size'] or sha256(payload).hexdigest() != row['sha256']:
        raise ValueError('The private native bedroom collider section digest changed.')
    return row, payload


def main():
    source = DATA / REPORT
    if source.resolve(strict=True) != source or source.stat().st_size != PLAN_BYTES:
        raise ValueError('Use the exact admitted private bedroom partition plan.')
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != PLAN_SHA:
        raise ValueError('The admitted bedroom partition changed.')
    plan = json.loads(raw)
    if (plan['geometry_partition_verified'] is not True or plan['source_face_count'] != 245
            or plan['planned_primitive_count'] != 384 or len(plan['cross_section_seams']) != 33):
        raise ValueError('The admitted plan no longer covers the full source geometry.')
    template, items = load_typed_building()
    counts = building_counts(template, items)
    native = verify_geometry(template, items, counts)
    if (tuple(row['source_section'] for row in plan['sections']) != (0, 1, 2)
            or tuple(len(row['grid_vertices']) for row in plan['sections']) != (148, 165, 92)):
        raise ValueError('The admitted three collider sections changed.')
    output = ingredient(NAME)
    if output.exists():
        raise ValueError('The private full-bedroom geometry stage already exists.')
    files = []
    with TemporaryDirectory(dir=output.parent, prefix=f'.{output.name}-') as directory:
        stage = Path(directory)
        if stage.parent != output.parent or stage.resolve(strict=True) != stage:
            raise ValueError('Expected a direct private stage for generated collision.')
        for section in plan['sections']:
            ordinal = section['source_section']
            vertices = [tuple(point) for point in section['grid_vertices']]
            faces = [tuple(row['vertex_indices']) for row in section['primitives']]
            payload, proof = write_geometry(template, items, counts, native, vertices, faces)
            name = f'bedroom-section-{ordinal}.trcol'
            with (stage / name).open('xb') as file:
                file.write(payload)
            files.append({'source_section': ordinal, 'staged_filename': name, 'size': len(payload),
                          'sha256': sha256(payload).hexdigest(), **proof})
        report = {'kind': 'violet_bedroom_full_collision_geometry', 'plan_sha256': PLAN_SHA,
                  'stock_template_sha256': sha256(template).hexdigest(), 'source_faces': plan['source_face_count'],
                  'verified_partition_seams': len(plan['cross_section_seams']), 'files': files,
                  'material_and_flag_mapping_verified': False, 'native_registration_and_contact_verified': False}
        with (stage / 'receipt.json').open('x', encoding='utf-8') as file:
            json.dump(report, file, indent=2, allow_nan=False)
            file.write('\n')
        stage.rename(output)
    print(json.dumps({'ingredient': NAME, 'source_faces': report['source_faces'],
                      'verified_primitives': sum(row['verified_geometric_primitives'] for row in files),
                      'verified_partition_seams': report['verified_partition_seams']}), flush=True)


if __name__ == '__main__':
    main()
