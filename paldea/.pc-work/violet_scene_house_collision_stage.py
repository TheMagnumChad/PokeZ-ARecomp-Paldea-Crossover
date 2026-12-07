"""Prepare one provisional house collider in the proven native gate template."""
from hashlib import sha256
import json
from math import gcd
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_collision_convert import (
    convert_selected_collision, data_range, encode_gate_mesh, item, normal, validate_gate_proof,
)
from violet_scene_collision_tags import DONOR, NATIVE, staged_collision
from violet_scene_house_palette_probe import (
    DATA, SHAPE_DATA, inspect_verified_house, read_mapped_palette, receipt, typed_span,
)
from violet_scene_house_simd_probe import inspect_simd
from violet_scene_legacy_geometry import vertex
from violet_scene_stage import LAYER, asset_path, ingredient


NAME = 'violet-house-native-collision-01'
HOUSE_SHA = '2831341c91996e736a47ae3e5ecdd24aa3ba0f5acd2e26550ac30d3ca3ba66ff'
GATE_SHA = '9d262ff8d3a209894ad9feaa8c2f42a388da067deb4f97f602245a6950371e4d'
STUDIO_CONVERTED_SHA = '068b84f361c154341d435f1be248c5b8415e74aa7a1d13a58ff8419e38ceb7ea'
GATE_PATH = 'field/model/t1/t1_b/t1_b_passage_gate/t1_b_passage_gate_col.trcol'
FACE_ITEM = 'hknpMeshShape::GeometrySection::Primitive'
SECTION_ITEM = 'hknpMeshShape::GeometrySection'
WIDTHS = (21, 21, 22)
UNITS = 512


def dot(left, right):
    return sum(a * b for a, b in zip(left, right))


def grid_edge_split(grid, triangle):
    a, b, c = triangle
    choices = []
    for start, end, tip in ((a, b, c), (b, c, a), (c, a, b)):
        delta = tuple(last - first for first, last in zip(grid[start], grid[end]))
        divisions = gcd(*delta)
        if divisions > 1:
            choices.append((dot(delta, delta), start, end, tip, delta, divisions))
    return max(choices, key=lambda row: row[0], default=None)


def grid_edge_point(references, grid, split):
    _, start, end, _, delta, divisions = split
    # Use the same source interpolation parameter as the exact native grid point.
    part = divisions // 2
    fraction = part / divisions
    reference = tuple(first + (last - first) * fraction for first, last in zip(references[start], references[end]))
    midpoint = tuple(first + step // divisions * part for first, step in zip(grid[start], delta))
    return reference, midpoint


def subdivide_triangles(vertices, originals):
    if len(vertices) != 40 or len(originals) != 20:
        raise ValueError('house_conversion_exact_source_capacity_changed')
    references, encoded = list(vertices), list(vertices)
    grid = [tuple(round(value * UNITS) for value in point) for point in vertices]
    triangles, bisections = [], []
    for a, b, c, d in originals:
        if len({a, b, c, d}) == 4:
            triangles.extend(((a, b, c, c), (a, c, d, d)))
            continue
        if c != d or len({a, b, c}) != 3:
            raise ValueError('house_conversion_unsupported_face_encoding')

        split = grid_edge_split(grid, (a, b, c))
        if split is None:
            raise ValueError('house_conversion_no_exact_native_grid_edge_split')
        _, start, end, tip, _, _ = split
        reference, midpoint = grid_edge_point(vertices, grid, split)
        middle = len(encoded)
        references.append(reference)
        encoded.append(tuple(value / UNITS for value in midpoint))
        bisections.append((start, end, middle))
        triangles.extend(((start, middle, tip, tip), (middle, end, tip, tip)))

    if len(triangles) != 40 or len(bisections) != 2 or len(encoded) != 42:
        raise ValueError('house_conversion_exact_split_capacity_changed')
    return encoded, references, triangles, bisections


def verify_encoded_surfaces(payload, rows, references, triangles, bisections):
    begin, end = data_range(payload)
    data = memoryview(payload)[begin:end]
    section, _ = item(rows, SECTION_ITEM)
    face_at, count = item(rows, FACE_ITEM)
    vertex_at = face_at + 4 * count
    stored_faces = tuple(struct.iter_unpack('<4B', data[face_at:vertex_at]))
    if stored_faces != tuple(triangles):
        raise ValueError('house_conversion_serialized_faces_differ')
    origin = struct.unpack_from('<3i', data, section + 16)
    quantized = tuple(struct.iter_unpack('<3H', data[vertex_at:vertex_at + 6 * len(references)]))
    if len(quantized) != len(references):
        raise ValueError('house_conversion_serialized_vertices_truncated')
    decoded = [tuple((value + base) / UNITS for value, base in zip(point, origin)) for point in quantized]
    maximum_error = max(abs(a - b) for source, native in zip(references, decoded) for a, b in zip(source, native))
    if maximum_error > 0.5 / UNITS + 1e-12:
        raise ValueError('house_conversion_source_surface_rounding_exceeded')

    native_normals = []
    for a, b, c, _ in stored_faces:
        source_normal = normal(references[a], references[b], references[c])
        native_normal = normal(quantized[a], quantized[b], quantized[c])
        if dot(source_normal, native_normal) <= 0:
            raise ValueError('house_conversion_triangle_degenerate_or_reversed')
        native_normals.append(native_normal)
    if any(dot(a, b) <= 0 for a, b in zip(native_normals[::2], native_normals[1::2])):
        raise ValueError('house_conversion_subdivided_face_folded')
    for start, end, middle in bisections:
        a, b, c = (quantized[index] for index in (start, end, middle))
        edge = tuple(y - x for x, y in zip(a, b))
        shift = tuple(y - x for x, y in zip(a, c))
        if any(normal(a, b, c)) or not 0 < dot(edge, shift) < dot(edge, edge):
            raise ValueError('house_conversion_bisection_left_native_grid_edge')

    # The corresponding triangle points are affine combinations of these same
    # corners, so their per-axis error is bounded by the greatest corner error.
    return {'native_triangles_checked': len(stored_faces), 'exact_native_edge_bisections': len(bisections),
            'maximum_source_surface_coordinate_error_bound': maximum_error,
            'native_coordinate_units_per_world_unit': UNITS}


def check_house_witness(report):
    best = report['layouts_in_rank_order'][0]
    if (report['selection_status'] != 'unique_top_rank_with_partial_evidence'
            or report['highest_rank_layout_count'] != 1 or report['fully_corroborated_layout_count'] != 0
            or report['vertex_positions_verified'] or report['distinct_coherent_simd_aabbs'] != 4
            or tuple(best['widths']) != WIDTHS or tuple(best['packed_fields_in_section_order']) != (0, 1, 2)
            or best['independent_one_to_one_aabb_matches'] != 4 or best['nondegenerate_faces'] != 20
            or best['nondegenerate_triangles'] != 2 or best['planar_convex_quads'] != 18
            or any(row['independent_one_to_one_aabb_matches'] for row in report['layouts_in_rank_order'][1:])):
        raise ValueError('house_conversion_simd_evidence_changed')


def stage():
    simd = receipt(DATA / 'violet-house-a02-simd-proof-01.json')
    palette = receipt(DATA / 'violet-house-a02-palette-proof-01.json')
    if (not simd['source_unchanged'] or not palette['source_unchanged']
            or simd['collider_sha256'] != HOUSE_SHA or palette['collider_sha256'] != HOUSE_SHA):
        raise ValueError('house_conversion_missing_exact_donor_receipts')
    check_house_witness(simd)

    native_meta, _, native = staged_collision(NATIVE)
    native_control = native_meta['native_collision_control']
    native_types = receipt(DATA / 'violet-collision-item-types-01.json')['za_native']
    native_proof = receipt(DATA / 'violet-native-collision-quantization-01.json')
    if (sha256(native).hexdigest(), native_control['native_sha256'], native_types['sha256'], native_proof['sha256']) != (GATE_SHA,) * 4:
        raise ValueError('house_conversion_exact_native_gate_digest_changed')
    if native_control['native_source_path'] != GATE_PATH:
        raise ValueError('house_conversion_exact_native_gate_owner_changed')
    validate_gate_proof(native_proof)
    rows = native_types['resolved_item_records']
    _, native_capacity = item(rows, FACE_ITEM)
    vertex_sizes = sorted(row['count'] for row in rows if row['type_name'] == 'hkUint8')
    if native_capacity != 40 or vertex_sizes != [10, 6 * 68 + 2]:
        raise ValueError('house_conversion_exact_native_capacity_changed')

    _, _, studio = staged_collision(DONOR)
    _, studio_proof = convert_selected_collision(studio, native)
    if studio_proof['converted_sha256'] != STUDIO_CONVERTED_SHA:
        raise ValueError('house_conversion_prior_studio_output_changed')

    def convert(data, items, geometry):
        check_house_witness(inspect_simd(data, items, geometry, palette))
        _, _, _, mapped, words = read_mapped_palette(data, items, geometry)
        shape, _ = typed_span(data, items, SHAPE_DATA)
        low, high = struct.unpack_from('<3f', shape, 16), struct.unpack_from('<3f', shape, 32)
        steps = tuple((hi - lo) / ((1 << width) - 1) for lo, hi, width in zip(low, high, WIDTHS))
        vertices = tuple(vertex(word, WIDTHS, low, steps) for word in words)
        encoded, references, triangles, bisections = subdivide_triangles(vertices, mapped)
        payload, node_count = encode_gate_mesh(native, rows, native_proof, encoded, triangles)
        verified = verify_encoded_surfaces(payload, rows, references, triangles, bisections)
        return dict(verified, _payload=payload, source_vertices=len(vertices), source_primitives=len(mapped),
                    converted_vertices=len(encoded), native_primitives=len(triangles), checked_bvh_nodes=node_count,
                    native_template_sha256=GATE_SHA, native_template_path=GATE_PATH,
                    studio_conversion_sha256_reverified=STUDIO_CONVERTED_SHA,
                    source_layout_evidence=simd['selection_status'], source_layout_independent_simd_matches=4,
                    source_widths=WIDTHS, source_axes=(0, 1, 2), source_vertex_positions_verified=False,
                    native_load_verified=False, physical_contact_verified=False)

    conversion = inspect_verified_house(convert, required_sha=HOUSE_SHA)
    if any(conversion[field] != simd[field] or conversion[field] != palette[field]
           for field in ('collision_path', 'member_hash', 'owner')):
        raise ValueError('house_conversion_exact_donor_owner_changed')
    payload = conversion.pop('_payload')
    digest = sha256(payload).hexdigest()
    conversion['converted_sha256'] = digest
    source_path = asset_path(conversion['collision_path'])
    relative = LAYER / source_path
    root = ingredient(NAME)
    root.mkdir(parents=True)
    target = root / relative
    target.parent.mkdir(parents=True)
    with target.open('xb') as out:
        out.write(payload)
    report = {'kind': 'violet_house_native_collision', 'ingredient': NAME,
              'files': [{'logical_path': source_path, 'relative_file': relative.as_posix(),
                         'sha256': digest, 'size': len(payload)}], 'collision_conversion': conversion}
    with (root / 'receipt.json').open('x', encoding='utf-8') as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write('\n')
    print(json.dumps({'ingredient': NAME, 'converted_vertices': conversion['converted_vertices'],
                      'native_primitives': conversion['native_primitives'],
                      'studio_digest_reverified': True, 'native_load_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        stage()
    except (OSError, ValueError, KeyError, TypeError, struct.error, AssertionError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,80}', str(error)) else None
        print(json.dumps({'house_conversion_stage_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
