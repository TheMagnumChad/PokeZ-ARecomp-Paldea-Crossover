"""Locate the exact Academy grid failure without writing collision payloads."""

from hashlib import sha256
from itertools import product
import json
from math import ceil, floor, hypot
import re
import struct

from violet_scene_academy_collision_geometry import DATA, geometry, read_exact_geometry, typed_span
from violet_scene_academy_geometry_fit import UNITS, dot, source_polygon
from violet_scene_collision_convert import normal, planar_quad
from violet_scene_enrollment_attribution import bounded


FIT_SHA = '24b3a8b1cc8cb70f38ef1c6a35ea9281b7534c73fe1a6dc61fa00107577d26d4'
PRIMITIVE, SECTION, SECTION_START, SECTION_FACES = 1002, 12, 982, 88
GRID_ERROR = 0.5 / UNITS + 1e-12
AC, BD = ((0, 1, 2), (0, 2, 3)), ((0, 1, 3), (1, 2, 3))


def accepted_fit():
    raw, _ = bounded(DATA / 'violet-academy-fixed-layout-feasibility-01.json', 32 * 1024)
    if sha256(raw).hexdigest() != FIT_SHA:
        raise ValueError('academy_1002_accepted_feasibility_digest_changed')
    report = json.loads(raw)
    if (report['source_face_count'] != 1232 or report['donor']['source_unchanged'] is not True
            or report['game_payload_written'] is not False or report['exact_fixed_slot_partition_found'] is not False
            or report['donor']['grid_failures'] != [{'source_primitive': PRIMITIVE, 'section': SECTION,
                                                      'reason': 'possible_degenerate_or_reversed_native_triangle'}]):
        raise ValueError('academy_1002_prior_first_grid_failure_changed')
    return report['donor']['source']


def part_observation(points, grid, indices):
    a = normal(*(points[index] for index in indices))
    b = normal(*(grid[index] for index in indices))
    return {'corner_ordinals': indices, 'source_double_area_world_units_sq': hypot(*a),
            'native_double_area_grid_units_sq': hypot(*b), 'source_to_grid_normal_dot': dot(a, b),
            'positive_winding_preserved': dot(a, b) > 0}


def valid_polygon(points, grid):
    if len(set(grid)) != len(grid):
        return False
    triangles = AC[:1] if len(points) == 3 else (*AC, *BD)
    return all(dot(normal(*(points[i] for i in tri)), normal(*(grid[i] for i in tri))) > 0 for tri in triangles)


def one_vertex_alternates(point, current):
    options = [tuple(q for q in sorted({floor(value * UNITS), ceil(value * UNITS)})
                     if abs(value - q / UNITS) <= GRID_ERROR) for value in point]
    return [candidate for candidate in product(*options) if candidate != current]


def audit_primitive(faces, vertices, budget):
    ids = faces[PRIMITIVE]
    points = tuple(vertices[key] for key in ids)
    baseline = {key: tuple(round(value * UNITS) for value in point) for key, point in vertices.items()}
    grid = tuple(baseline[key] for key in ids)
    exact, _, failure = source_polygon(points)
    if exact != grid or failure != 'possible_degenerate_or_reversed_native_triangle':
        raise ValueError('academy_1002_previous_failure_not_reproduced')
    canon = AC[:1] if len(ids) == 3 else AC
    canonical = [part_observation(points, grid, triangle) for triangle in canon]
    alternate = [part_observation(points, grid, triangle) for triangle in BD] if len(ids) == 4 else []
    refs = [part['corner_ordinals'] for part in canonical if not part['positive_winding_preserved']]
    result = {'source_primitive': PRIMITIVE, 'source_section': SECTION, 'section_local_primitive': PRIMITIVE - SECTION_START,
              'source_corner_count': len(ids), 'canonical_ac_parts': canonical, 'alternate_bd_parts': alternate,
              'unpreserved_canonical_parts': refs,
              'maximum_nearest_corner_axis_error_world_units': max(
                  abs(value - q / UNITS) for point, coded in zip(points, grid) for value, q in zip(point, coded))}
    if len(ids) == 4:
        reference = normal(*points[:3])
        result['source_abc_plane_distance_of_d'] = (abs(dot(reference, tuple(b - a for a, b in zip(points[0], points[3]))))
                                                    / hypot(*reference) if any(reference) else None)
        result['source_passes_existing_planar_convex_quad_gate'] = bool(planar_quad(points, (0, 1, 2, 3)))
    if not refs:
        return dict(result, outcome='nearest_grid_preserves_canonical_parts_alternate_gate_only', tested_half_cell_alternates=0)

    tested = 0
    supported = []
    coincident_blocks = 0
    for position, key in enumerate(ids):
        options = one_vertex_alternates(vertices[key], baseline[key])
        if options and any(other != key and point == vertices[key] for other, point in vertices.items()):
            coincident_blocks += 1
            continue
        incident = [(ordinal, face) for ordinal, face in faces.items() if key in face]
        for option in options:
            budget.check()
            tested += 1
            if all(valid_polygon(tuple(vertices[vertex] for vertex in face),
                                 tuple(option if vertex == key else baseline[vertex] for vertex in face))
                   for _, face in incident):
                supported.append({'source_corner_ordinal': position, 'source_vertex_identity': key,
                                  'grid_delta_xyz': tuple(a - b for a, b in zip(option, baseline[key])),
                                  'incident_source_face_count': len(incident),
                                  'maximum_adjusted_axis_error_world_units': max(
                                      abs(a - b / UNITS) for a, b in zip(vertices[key], option))})
    status = 'one_supported_half_cell_alternate' if len(supported) == 1 else (
        'multiple_half_cell_alternates' if supported else 'no_supported_single_vertex_half_cell_alternate')
    return dict(result, outcome=status, tested_half_cell_alternates=tested, supported_half_cell_alternates=supported,
                exact_coincident_distinct_id_patch_candidates_withheld=coincident_blocks)


def source_faces(data, items, layout, budget):
    refs, count = typed_span(data, items, 'hkUint16', 2)
    shared_ids = tuple(value for value, in struct.iter_unpack('<H', refs))
    if count != 2612 or len(shared_ids) != count:
        raise ValueError('academy_1002_shared_palette_reference_extent_changed')
    faces, vertices = {}, {}

    def observe(part, source_faces, packed, shared, *_):
        start_packed, start_shared, start_face, _ = part['starts']
        if part['ordinal'] == SECTION and (start_face, len(source_faces)) != (SECTION_START, SECTION_FACES):
            raise ValueError('academy_1002_source_section_extent_changed')
        keys = [('section_local_packed', start_packed + index) for index in range(len(packed))]
        keys.extend(('shared_palette', shared_ids[start_shared + index]) for index in range(len(shared)))
        for key, position in zip(keys, packed + shared):
            if vertices.setdefault(key, position) != position:
                raise ValueError('academy_1002_shared_palette_position_changed_across_sections')
        for ordinal, (a, b, c, d) in enumerate(source_faces, start_face):
            faces[ordinal] = tuple(keys[index] for index in ((a, b, c) if c == d else (a, b, c, d)))

    geometry(data, items, layout, budget, observe=observe)
    if list(faces) != list(range(1232)):
        raise ValueError('academy_1002_source_face_order_or_count_changed')
    return faces, vertices


def inspect(data, items, layout, budget):
    faces, vertices = source_faces(data, items, layout, budget)
    return audit_primitive(faces, vertices, budget)


def main():
    expected = accepted_fit()
    result = read_exact_geometry(inspect)
    if result['source'] != expected:
        raise ValueError('academy_1002_exact_donor_source_changed')
    result.update(accepted_fixed_fit_receipt_sha256=FIT_SHA, native_units_per_world_unit=UNITS,
                  half_cell_axis_error_limit_world_units=GRID_ERROR, geometry_or_material_assignment_written=False,
                  native_slot_order_fit_verified=False, native_quad_part_semantics_verified=False,
                  physical_contact_verified=False)
    with (DATA / 'violet-academy-primitive-1002-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write('\n')
    print(json.dumps({'source_primitive': PRIMITIVE, 'outcome': result['outcome'],
                      'canonical_parts_missing': len(result['unpreserved_canonical_parts']),
                      'tested_half_cell_alternates': result['tested_half_cell_alternates']}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'academy_primitive_1002_probe_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
