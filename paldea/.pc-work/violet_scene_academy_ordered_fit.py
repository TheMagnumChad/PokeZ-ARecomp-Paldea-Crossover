"""Dry-run the exact Academy surface in original face and native slot order."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
import re
from time import monotonic

from violet_academy_primitive_1002 import FIT_SHA, GRID_ERROR, PRIMITIVE, audit_primitive, source_faces
from violet_scene_academy_collision_geometry import DATA, _Budget, read_exact_geometry
from violet_scene_academy_geometry_fit import DIGEST, UNITS, section_grid_fits, source_polygon
from violet_scene_enrollment_attribution import bounded


DIAGONAL_SHA = '1386d1b9cd43549308cced2ae20df0452a2aa80a4207e2bff70101479255d748'
OUTPUT = 'violet-academy-ordered-fixed-layout-feasibility-02.json'
MODES = {'triangle': (1,), 'keep_quad': (1,), 'split_quad': (2,), 'optional_quad': (1, 2)}


def accepted_report(name, digest, *, cap=32 * 1024):
    raw, _ = bounded(DATA / name, cap)
    if sha256(raw).hexdigest() != digest:
        raise ValueError('academy_ordered_fit_prior_report_changed')
    return json.loads(raw)


def read_donor(data, items, layout, budget, diagonal):
    source, points = source_faces(data, items, layout, budget)
    current = json.loads(json.dumps(audit_primitive(source, points, budget)))
    if (current['outcome'] != 'nearest_grid_preserves_canonical_parts_alternate_gate_only'
            or current['source_passes_existing_planar_convex_quad_gate'] is not True
            or current['source_abc_plane_distance_of_d'] > GRID_ERROR or current['unpreserved_canonical_parts']
            or any(diagonal.get(key) != value for key, value in current.items())):
        raise ValueError('academy_ordered_fit_exact_ac_diagonal_witness_changed')
    quantized = {key: tuple(round(value * UNITS) for value in point) for key, point in points.items()}
    maximum = max(abs(value - word / UNITS) for key, point in points.items() for value, word in zip(point, quantized[key]))
    if maximum > GRID_ERROR:
        raise ValueError('academy_ordered_fit_axis_error_exceeds_half_cell')
    faces, failures = [], []
    for ordinal, keys in source.items():
        grid, can_split, error = source_polygon(tuple(points[key] for key in keys))
        if grid != tuple(quantized[key] for key in keys):
            raise ValueError('academy_ordered_fit_shared_palette_grid_changed')
        if error and ordinal != PRIMITIVE:
            failures.append({'source_primitive': ordinal, 'reason': error})
        mode = ('split_quad' if ordinal == PRIMITIVE else 'triangle' if len(keys) == 3 else
                'optional_quad' if can_split else 'keep_quad')
        faces.append((ordinal, keys, mode))
    used = {key for _, keys, _ in faces for key in keys}
    rounded = defaultdict(set)
    for key in used:
        rounded[quantized[key]].add(points[key])
    edges = Counter(frozenset((left, right)) for _, keys, _ in faces for left, right in zip(keys, (*keys[1:], keys[0])))
    return {'_faces': faces, '_quantized': quantized, 'grid_failures': failures, 'maximum_axis_error': maximum,
            'distinct_used_source_palette_identities': len(used), 'shared_source_perimeter_edges': sum(count > 1 for count in edges.values()),
            'new_coincident_grid_positions_with_distinct_source_coordinates': sum(len(origins) > 1 for origins in rounded.values())}


def masks(slot):
    length = slot['faces']
    if not 0 < length <= 256 or not 0 < slot['vertices'] <= 256:
        raise ValueError('academy_ordered_fit_native_capacity_changed')
    quads, triangles = (set(slot[f'{mode}_slots']) for mode in ('quad', 'triangle'))
    if not set(slot['odd_key_slots']) <= quads or quads & triangles or any(i not in range(length) for i in quads | triangles):
        raise ValueError('academy_ordered_fit_native_reserved_slot_shape_changed')
    may_tri = sum(1 << i for i in range(length) if i not in quads)
    may_quad = sum(1 << i for i in range(length) if i not in triangles)
    pair = may_tri & (may_tri >> 1)
    return {'triangle': (may_tri, 0), 'keep_quad': (may_quad, 0),
            'split_quad': (0, pair), 'optional_quad': (may_quad, pair)}


def advance(states, permitted):
    single, split = permitted
    return ((states & single) << 1) | ((states & split) << 2)


def fits_grid(keys, quantized):
    return section_grid_fits([(min(axis), max(axis)) for axis in zip(*(quantized[key] for key in keys))])


def fill_section(faces, quantized, slot, prior, budget):
    reach, refused, allowed = {}, Counter(), masks(slot)
    full = 1 << slot['faces']
    for start in prior:
        budget.check()
        used = set()
        states = 1
        for index in range(start, min(len(faces), start + slot['faces'])):
            _, keys, mode = faces[index]
            used.update(keys)
            if len(used) > slot['vertices']:
                refused['distinct_source_vertex_capacity'] += 1
                break
            states = advance(states, allowed[mode])
            if not states:
                refused['reserved_native_slot_order'] += 1
                break
            if states & full and index + 1 not in reach:
                if fits_grid(used, quantized):
                    reach[index + 1] = start
                else:
                    refused['native_vertex_extent_or_aabb_grid'] += 1
    return reach, refused


def reconstruct(faces, quantized, slot):
    permitted = masks(slot)
    states = [1]
    for _, _, mode in faces:
        states.append(advance(states[-1], permitted[mode]))
    end, rows = slot['faces'], []
    for (ordinal, _, mode), before in zip(reversed(faces), reversed(states[:-1])):
        take = next((n for n in MODES[mode] if end >= n and (before & permitted[mode][n - 1]) & (1 << (end - n))), None)
        if take is None:
            raise ValueError('academy_ordered_fit_native_slot_traceback_invalid')
        rows.extend(((ordinal, 1), (ordinal, 0)) if take == 2 else ((ordinal, None),))
        end -= take
    used = {key for _, keys, _ in faces for key in keys}
    if end or len(rows) != slot['faces'] or len(used) > slot['vertices'] or not fits_grid(used, quantized):
        raise ValueError('academy_ordered_fit_reconstructed_section_invalid')
    return list(reversed(rows)), used


def plan_ordered(faces, quantized, slots, budget):
    frontier = {0: None}
    history = []
    for slot in slots:
        reach, refused = fill_section(faces, quantized, slot, frontier, budget)
        if not reach:
            return None, {'first_unreachable_native_section': slot['section'], 'input_prefix_states': len(frontier),
                          'largest_incoming_source_prefix': max(frontier), 'refused_transitions': dict(refused)}
        frontier = reach
        history.append(reach)
    if len(faces) not in frontier:
        return None, {'all_native_sections_visited': True, 'largest_reached_source_prefix': max(frontier),
                      'required_source_count': len(faces)}
    end, selected, usage = len(faces), [], Counter()
    for slot, reach in reversed(list(zip(slots, history))):
        start = reach[end]
        rows, used = reconstruct(faces[start:end], quantized, slot)
        usage.update(used)
        selected.append({'native_section': slot['section'], 'source_range': [start, end],
                         'distinct_source_palette_identities': len(used), 'source_face_by_native_slot': rows})
        end = start
    selected.reverse()
    rows = [row for section in selected for row in section['source_face_by_native_slot']]
    split = {ordinal for ordinal, part in rows if part == 0}
    expected = [(ordinal, part) for ordinal, _, mode in faces
                for part in ((0, 1) if ordinal in split else (None,))]
    if end or rows != expected or any((ordinal in split and 2 not in MODES[mode]) or
                                      (mode == 'split_quad' and ordinal not in split) for ordinal, _, mode in faces):
        raise ValueError('academy_ordered_fit_source_coverage_order_or_ac_parts_invalid')
    return {'native_sections': selected, 'source_palette_identities_reused_across_native_sections': sum(v > 1 for v in usage.values()),
            'all_perimeter_endpoints_keep_the_same_grid_by_source_identity': True,
            'same_native_section_distinct_source_identities_counted_separately': True}, None


def main():
    fit = accepted_report('violet-academy-fixed-layout-feasibility-01.json', FIT_SHA)
    diagonal = accepted_report('violet-academy-primitive-1002-01.json', DIAGONAL_SHA)
    donor = read_exact_geometry(lambda data, items, layout, budget: read_donor(data, items, layout, budget, diagonal))
    slots = fit['native_sections']
    if (fit['native_template_sha256'] != DIGEST or [row['section'] for row in slots] != list(range(25))
            or sum(row['faces'] for row in slots) != 1903 or sum(row['vertices'] for row in slots) != 2705
            or donor['source'] != fit['donor']['source'] or diagonal['source'] != donor['source']):
        raise ValueError('academy_ordered_fit_exact_source_or_stock_allocation_changed')
    faces, quantized = donor.pop('_faces'), donor.pop('_quantized')
    budget = _Budget()
    budget.deadline = monotonic() + 12
    assignment, failure = (None, 'donor_quantization_failure') if donor['grid_failures'] else plan_ordered(faces, quantized, slots, budget)
    report = {'source_primitive_count': len(faces), 'donor': donor, 'prior_fit_sha256': FIT_SHA, 'prior_diagonal_sha256': DIAGONAL_SHA,
              'native_template_sha256': DIGEST, 'mandatory_adjacent_ac_split_primitive': PRIMITIVE,
              'exact_ordered_native_slot_fit': assignment is not None, 'exact_ordered_assignment': assignment,
              'first_partition_blocker': failure, 'game_payload_written': False, 'material_equivalence_verified': False,
              'native_tree_write_or_physical_contact_verified': False}
    with (DATA / OUTPUT).open('x', encoding='utf-8') as out:
        json.dump(report, out, separators=(',', ':'), allow_nan=False)
        out.write('\n')
    print(json.dumps({'source_primitive_count': len(faces), 'grid_failures': len(donor['grid_failures']),
                      'exact_ordered_native_slot_fit': assignment is not None, 'first_partition_blocker': failure}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'academy_ordered_fit_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
