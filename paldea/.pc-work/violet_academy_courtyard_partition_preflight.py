"""Find a minimum ordered courtyard partition under the established geometry limits."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from math import floor
from pathlib import Path
import json
import re
import struct
import sys
from time import monotonic
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_academy_courtyard_grid_preflight import (ARRAYS, COLLIDER_SHA, HEX, IMAGE, ORIGINAL_COUNTS, OWNER, PATH,
                                                   PRIVATE, PRIOR_SHA, SPAN, TRIANGLE, UNITS, Archive, _Budget,
                                                   admitted_arrival, bounded, count_items, data_range, decode_items,
                                                   fnv, geometry, partitions, raw_role, read_member, require,
                                                   section_grid_fits, section_layout, snap, source_stamp, triangle_measure,
                                                   typed_span)
from violet_scene_bedroom_collision_partition import CAPACITY, GATE_BUILDING_SHA, VERTEX_CAPACITY, edges


class Triangle(NamedTuple):
    section: int
    face: int
    part: int
    keys: tuple
    quad_diagonal: tuple | None


def source_triangles(payload, budget, prior):
    items, _ = decode_items(payload)
    counts = count_items(items)
    layout = section_layout(payload, items, expected_sections=2)
    parts = partitions(layout, expected_sections=2, expected_counts=tuple(counts[name] for name, _ in ARRAYS))
    start, stop = data_range(payload)
    data = memoryview(payload)[start:stop]
    refs, _ = typed_span(data, items, 'hkUint16', 2, zero_alignment=15)
    refs = tuple(index for index, in struct.iter_unpack('<H', refs))
    sections, points = [], {}

    def collect(part, faces, local, shared, *_):
        section = part['ordinal']
        local_at, shared_at, first, _ = part['starts']
        require((first, len(faces)) == (prior[section]['primitive_start'], prior[section]['primitive_count'])
                and part['variants']['packed_first']['section_aabb_endpoints_match'], 'courtyard_partition_source_section_changed')
        keys = tuple(('packed', local_at + index) for index in range(len(local)))
        keys += tuple(('shared', index) for index in refs[shared_at:shared_at + len(shared)])
        coordinates = local + shared
        require(len(keys) == len(coordinates), 'courtyard_partition_palette_extent_changed')
        for key, point in zip(keys, coordinates):
            require(points.setdefault(key, point) == point, 'courtyard_partition_original_shared_position_changed')
        triangles, grammar = [], Counter()
        for ordinal, face in enumerate(faces, first):
            role = raw_role(face)
            require(role in ORIGINAL_COUNTS and max(face) < len(keys), 'courtyard_partition_source_face_grammar_changed')
            grammar[role] += 1
            rings = ((0, 1, 2),) if role == TRIANGLE else ((0, 1, 2), (0, 2, 3))
            diagonal = None if role == TRIANGLE else tuple(sorted((keys[face[0]], keys[face[2]])))
            for subpart, corners in enumerate(rings):
                identities = tuple(keys[face[index]] for index in corners)
                source = tuple(points[key] for key in identities)
                require(triangle_measure(source, tuple(map(snap, source)))[0] == 'positive_normal_dot',
                        'courtyard_partition_previously_proven_grid_triangle_changed')
                triangles.append(Triangle(section, ordinal, subpart, identities, diagonal))
        require(dict(grammar) == prior[section]['original_grammar'], 'courtyard_partition_original_triangle_quad_counts_changed')
        sections.append(triangles)

    geometry(data, items, layout, budget, observe=collect, partition=parts, zero_alignment=15)
    require(len(sections) == 2 and sum(map(len, sections)) == 469, 'courtyard_partition_exact_triangle_coverage_changed')
    return sections, points


def best_blocks(triangles, grid, floors, budget):
    """Minimize cells, then cuts through an original quad, then prefer the earliest fuller cells."""
    count = len(triangles)
    best = {count: (0, 0, count)}
    impossible_singles = []
    tested = 0
    for start in range(count - 1, -1, -1):
        budget.check()
        used = set()
        low, high, origin = [float('inf')] * 3, [float('-inf')] * 3, [float('inf')] * 3
        for stop in range(start + 1, min(start + CAPACITY, count) + 1):
            add = set(triangles[stop - 1].keys) - used
            used.update(add)
            for key in add:
                for axis, value in enumerate(grid[key]):
                    low[axis] = min(low[axis], value)
                    high[axis] = max(high[axis], value)
                    origin[axis] = min(origin[axis], floors[key][axis])
            fits = len(used) <= VERTEX_CAPACITY and all(0 <= a - base <= b - base <= 65535
                                                        for a, b, base in zip(low, high, origin))
            if not fits:
                if stop == start + 1:
                    impossible_singles.append((triangles[start].face, triangles[start].part, 'native_vertex_words_or_capacity'))
                break
            tested += 1
            if not section_grid_fits(zip(low, high)):
                if stop == start + 1:
                    impossible_singles.append((triangles[start].face, triangles[start].part, 'native_broadphase_extent'))
                continue
            if stop not in best:
                continue
            cells, cuts, _ = best[stop]
            cuts_quad = stop < count and triangles[stop - 1].face == triangles[stop].face
            proposal = (cells + 1, cuts + cuts_quad, -stop)
            if start not in best or proposal < best[start]:
                best[start] = proposal
    if 0 not in best:
        return [], tested, sorted(impossible_singles)
    blocks, start = [], 0
    while start < count:
        stop = -best[start][2]
        blocks.append(triangles[start:stop])
        start = stop
    return blocks, tested, []


def readback(blocks, grid, floors):
    encoded_edge_uses, encoded_vertex_uses = defaultdict(list), defaultdict(list)
    summaries = []
    for index, triangles in enumerate(blocks):
        keys = {key for triangle in triangles for key in triangle.keys}
        origin = tuple(min(floors[key][axis] for key in keys) for axis in range(3))
        positions = tuple(grid[key] for key in keys)
        bounds = tuple((min(axis), max(axis)) for axis in zip(*positions))
        require(len(triangles) <= CAPACITY and len(keys) <= VERTEX_CAPACITY and section_grid_fits(bounds),
                'courtyard_partition_chosen_cell_exceeds_template_caps')
        roundtrip = {}
        for key in keys:
            local = struct.pack('<3H', *(word - base for word, base in zip(grid[key], origin)))
            reconstructed = tuple(word + base for word, base in zip(struct.unpack('<3H', local), origin))
            require(reconstructed == grid[key], 'courtyard_partition_chosen_cell_grid_readback_changed')
            roundtrip[key] = struct.pack('<3i', *reconstructed)
            encoded_vertex_uses[key].append((index, triangles[0].section, roundtrip[key]))
        for triangle in triangles:
            for left, right in edges(triangle.keys):
                a, b = edge = tuple(sorted((left, right)))
                encoded_edge_uses[edge].append((index, triangle.section, edge != triangle.quad_diagonal, roundtrip[a], roundtrip[b]))
        first, last = triangles[0], triangles[-1]
        summaries.append({'block': index, 'source_section': first.section, 'first_triangle': [first.face, first.part],
                          'last_triangle': [last.face, last.part], 'primitive_count': len(triangles), 'vertex_count': len(keys),
                          'grid_span_xyz_units': [hi - low for low, hi in bounds], 'reserved_slots_unresolved': CAPACITY - len(triangles)})
    shared_vertices, cross_source_shared_vertices = 0, 0
    for key, uses in encoded_vertex_uses.items():
        if len(uses) <= 1:
            continue
        require(len({entry[2] for entry in uses}) == 1, 'courtyard_partition_cross_cell_world_vertex_bytes_changed')
        shared_vertices += 1
        cross_source_shared_vertices += key[0] == 'shared' and len({entry[1] for entry in uses}) > 1
    cross_block, perimeter, cross_source_perimeter, diagonal = 0, 0, 0, 0
    for uses in encoded_edge_uses.values():
        if len({entry[0] for entry in uses}) <= 1:
            continue
        require(len({entry[3:] for entry in uses}) == 1, 'courtyard_partition_cross_cell_world_endpoint_bytes_changed')
        cross_block += 1
        perimeter += len({entry[0] for entry in uses if entry[2]}) > 1
        cross_source_perimeter += len({entry[1] for entry in uses if entry[2]}) > 1
        diagonal += len({entry[0] for entry in uses if not entry[2]}) > 1
    return summaries, {'cross_block_vertex_identities_matching_world_grid_bytes': shared_vertices,
                       'cross_source_section_shared_palette_vertices_preserved': cross_source_shared_vertices,
                       'cross_block_original_triangle_edges_matching_world_grid_bytes': cross_block,
                       'cross_block_original_perimeters_matching_world_grid_bytes': perimeter,
                       'cross_source_section_perimeters_preserved': cross_source_perimeter,
                       'cross_block_ac_diagonals_matching_world_grid_bytes': diagonal}


def partition_plan(sections, points, prior, budget):
    grid = {key: snap(point) for key, point in points.items()}
    floors = {key: tuple(floor(value * UNITS) for value in point) for key, point in points.items()}
    require(all(-2**31 <= value < 2**31 for values in (*grid.values(), *floors.values()) for value in values),
            'courtyard_partition_world_grid_exceeds_signed_contract')
    chosen, detail = [], []
    for section, triangles in enumerate(sections):
        blocks, intervals, refused = best_blocks(triangles, grid, floors, budget)
        chosen.extend(blocks)
        detail.append({'source_section': section, 'triangle_count': len(triangles), 'candidate_intervals_measured': intervals,
                       'minimum_contiguous_geometry_cells': len(blocks) if blocks else None,
                       'standalone_triangle_failures_if_no_complete_plan': refused})
    report = {'section_partitions': detail, 'all_source_triangle_identities_covered': all(row['minimum_contiguous_geometry_cells'] for row in detail)}
    if report['all_source_triangle_identities_covered']:
        require([triangle for block in chosen for triangle in block] == [triangle for rows in sections for triangle in rows],
                'courtyard_partition_triangle_identity_or_order_changed')
        cells, seams = readback(chosen, grid, floors)
        require(seams['cross_source_section_perimeters_preserved'] == prior['same_endpoint_bytes_on_shared_perimeter_edges']
                and seams['cross_source_section_shared_palette_vertices_preserved'] == prior['same_original_u64_endpoint_and_native_world_grid_bytes'],
                'courtyard_partition_original_cross_section_endpoints_or_perimeters_changed')
        report.update(cells=cells, seams=seams, minimum_additional_split_boundaries=len(cells) - len(sections),
                      cuts_between_ac_halves=sum(a[-1].face == b[0].face for a, b in zip(chosen, chosen[1:])),
                      reserved_slots_unresolved=sum(cell['reserved_slots_unresolved'] for cell in cells))
    return report


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--grid-preflight-sha256', required=True)
    args = parser.parse_args()
    runs = PRIVATE / 'runs'
    grid_raw, _ = bounded(runs / 'paldea-violet-academy-courtyard-grid-preflight-01/child.log', 64 * 1024)
    prior_raw, _ = bounded(runs / 'paldea-violet-academy-courtyard-collision-01/child.log', 64 * 1024)
    require(HEX.fullmatch(args.grid_preflight_sha256) and sha256(grid_raw).hexdigest() == args.grid_preflight_sha256
            and sha256(prior_raw).hexdigest() == PRIOR_SHA, 'courtyard_partition_pinned_prior_reports_changed')
    grid, prior = json.loads(grid_raw), json.loads(prior_raw)
    seam = grid['shared_section_endpoints']
    require(grid['collider_sha256'] == prior['exact_member']['decoded_sha256'] == COLLIDER_SHA
            and grid['native_grid_units_per_world_unit'] == UNITS == 512
            and (grid['palette_order'], grid['quad_diagonal']) == ('packed_first', 'AC')
            and grid['all_triangle_results'] == {'positive_normal_dot': 469}
            and seam['same_endpoint_bytes_on_shared_perimeter_edges'] == seam['same_original_u64_endpoint_and_native_world_grid_bytes'] == 4
            and seam['mismatches'] == 0
            and (CAPACITY, VERTEX_CAPACITY) == (128, 179), 'courtyard_partition_proven_geometry_or_native_caps_changed')
    admitted_arrival()
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 17
    entry = prior['exact_member']
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == SPAN, 'courtyard_partition_pinned_owner_extent_changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        observed, payload, refusal = read_member(archive, OWNER, fnv(PATH), entry['decoded_size_declared'])
        require(refusal is None and observed == entry and archive.total_read == SPAN[1], 'courtyard_partition_exact_member_changed')
    sections, points = source_triangles(payload, budget, {row['section']: row for row in grid['sections']})
    report = partition_plan(sections, points, seam, budget)
    require(source_stamp(IMAGE) == stamp, 'courtyard_partition_original_romfs_changed')
    report.update(collider_sha256=COLLIDER_SHA, grid_preflight_sha256=args.grid_preflight_sha256,
                  native_template_sha256=GATE_BUILDING_SHA, native_caps={'primitives': CAPACITY, 'vertices': VERTEX_CAPACITY},
                  original_source_section_boundary_reserved=True, native_exact_fill_and_slot_roles_verified=False,
                  native_contact_verified=False, payload_output_bytes=0)
    print(json.dumps(report, allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'courtyard_partition_preflight_failed': type(error).__name__, 'reason': reason}), flush=True)
        sys.exit(1)
