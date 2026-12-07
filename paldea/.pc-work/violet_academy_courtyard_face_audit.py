"""Separate primitive grammar, decoded coincidence and conservative area failures."""

from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
from math import dist, hypot
from pathlib import Path
import re
import struct
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_academy_courtyard_resources import IMAGE, OWNER, PATH, PRIVATE, SPAN, admitted_arrival, bounded, require, source_stamp
from violet_poco_terrain_collision import count_items
from violet_scene_academy_collision import section_layout
from violet_scene_academy_collision_geometry import (ARRAYS, SHAPE_DATA, SHARED_WIDTHS, geometry, partitions,
                                                    positional_tolerance, typed_span)
from violet_scene_academy_collision_simd import compare_mixed
from violet_scene_collision_convert import data_range, normal
from violet_scene_dependencies import Archive, _Budget, fnv
from violet_scene_house_geometry_probe import decode_items
from violet_scene_house_simd_probe import SIMD, simd_bounds
from violet_scene_room_family import read_member


PRIOR_SHA = '9bbc24b1966f2ed3ce11819b89c5242b7db88e75b9220a90d919c9b75a3d5223'
COLLIDER_SHA = '9f9d141ee1d84b30448cf7af23894c84e8d6988a47732ae9e773eb200553eb8d'
MODES = ('packed_first', 'shared_first')
ORIGINAL_PASS = 'passes_original_area_gate'


def raw_role(face):
    count = len(set(face))
    if count < 3:
        if all(index == face[0] for index in face) and face[0] in (0, 255):
            return 'uniform_zero_or_ff_four_index_record'
        return 'fewer_than_three_distinct_indices'
    if count == 4:
        return 'four_distinct_indices'
    return 'repeated_final_triangle_index' if face[2] == face[3] else 'other_three_distinct_index_pattern'


def face_outcome(face, vertices, local_range, local_error, shared_error):
    indices = tuple(dict.fromkeys(face))
    if len(indices) < 3:
        return 'index_cardinality_collapse', 'not_a_four_distinct_index_record'
    points = tuple(vertices[index] for index in indices)
    if len(set(points)) != len(points):
        return 'decoded_coordinate_coincidence', 'not_tested_with_coincident_corners'
    a, b, c = points[:3]
    longest = max(dist(a, b) for a, b in combinations(points, 2))
    margin = tuple(max(a, b) for a, b in zip(local_error, shared_error))
    original_cut = 4 * hypot(*margin) * longest
    error_vectors = (local_error if index in local_range else shared_error for index in indices)
    face_margin = tuple(max(axis) for axis in zip(*error_vectors))
    referenced_cut = 4 * hypot(*face_margin) * longest
    primary = hypot(*normal(a, b, c))
    alternative = 'not_a_four_distinct_index_record'
    if len(points) == 4:
        d = points[3]
        primary = min(primary, hypot(*normal(a, c, d)))
        secondary = min(hypot(*normal(a, b, d)), hypot(*normal(b, c, d)))
        alternative = 'both_bd_halves_pass_original_scale' if secondary > original_cut else (
            'bd_half_zero_at_nominal_positions' if secondary == 0 else 'bd_positive_below_original_scale')
    if primary == 0:
        return 'ac_or_triangle_zero_at_nominal_positions', alternative
    if primary <= referenced_cut:
        return 'positive_area_below_referenced_palette_scale', alternative
    if primary <= original_cut:
        return 'positive_area_only_fails_section_wide_scale', alternative
    return ORIGINAL_PASS, alternative


def by_mode(faces, vertices, local_range, local_error, shared_error, start):
    outcomes, diagonals = Counter(), Counter()
    samples = defaultdict(list)
    statuses = []
    for ordinal, face in enumerate(faces, start):
        outcome, diagonal = face_outcome(face, vertices, local_range, local_error, shared_error)
        statuses.append(outcome)
        outcomes[outcome] += 1
        if outcome != ORIGINAL_PASS:
            diagonals[diagonal] += 1
            if len(samples[outcome]) < 8:
                samples[outcome].append(ordinal)
    return {'original_area_gate_and_finer_failure_counts': dict(outcomes),
            'alternate_bd_diagnostics_only_for_original_failures': dict(diagonals),
            'failure_ordinal_samples': dict(samples)}, statuses


def analyze(payload, expected, budget):
    items, _ = decode_items(payload)
    counts = count_items(items)
    require(dict(counts) == expected['typed_entry_counts'], 'courtyard_face_exact_item_counts_changed')
    layout = section_layout(payload, items, expected_sections=2)
    parts = partitions(layout, expected_sections=2, expected_counts=tuple(counts[name] for name, _ in ARRAYS))
    require(sorted(part['counts'][2] for part in parts) == [117, 125], 'courtyard_face_exact_section_size_changed')
    start, end = data_range(payload)
    data = memoryview(payload)[start:end]
    shape, _ = typed_span(data, items, SHAPE_DATA, 128)
    domain = tuple(zip(*(struct.unpack_from('<3f', shape, offset) for offset in (16, 32))))
    steps = tuple((hi - lo) / ((1 << width) - 1) for (lo, hi), width in zip(domain, SHARED_WIDTHS))
    margins = positional_tolerance(domain, steps)
    simd, simd_count = typed_span(data, items, SIMD, 128)
    require(0 < simd_count <= 512, 'courtyard_face_exact_simd_scope_changed')
    boxes, _ = simd_bounds(simd, tuple((lo - margin, hi + margin) for (lo, hi), margin in zip(domain, margins)))
    require(len(boxes) == expected['independent_simd_boxes_in_shape_domain'] == 322, 'courtyard_face_exact_simd_box_count_changed')
    sections = []

    def collect(part, faces, local, shared, local_error, shared_error):
        require(all(part['variants'][mode]['index_range_valid'] for mode in MODES), 'courtyard_face_exact_index_range_changed')
        first = part['starts'][2]
        scoped = {'section': part['ordinal'], 'primitive_start': first, 'primitive_count': len(faces),
                  'raw_index_pattern_counts': dict(Counter(map(raw_role, faces))),
                  'section_wide_positional_error_norm': hypot(*(max(a, b) for a, b in zip(local_error, shared_error))),
                  'local_palette_error_norm': hypot(*local_error), 'shared_palette_error_norm': hypot(*shared_error)}
        modes, diagnoses = {}, []
        for mode, vertices, local_slots in (
            ('packed_first', local + shared, range(len(local))),
            ('shared_first', shared + local, range(len(shared), len(shared) + len(local))),
        ):
            evidence, statuses = by_mode(faces, vertices, local_slots, local_error, shared_error, first)
            require(statuses.count(ORIGINAL_PASS) == part['variants'][mode]['nondegenerate_faces'],
                    'courtyard_face_existing_area_gate_readback_mismatch')
            modes[mode] = evidence
            diagnoses.append(statuses)
        tolerance = tuple(max(a, b) for a, b in zip(local_error, shared_error))
        comparison = compare_mixed(part, faces, local, shared, boxes, tolerance) if local else None
        scoped.update(palette_modes=modes, independent_simd_aabb_comparison=comparison,
                      primitives_where_palette_order_changes_failure_class=sum(a != b for a, b in zip(*diagnoses)))
        sections.append(scoped)

    result = geometry(data, items, layout, budget, observe=collect, partition=parts, zero_alignment=15)
    require(len(sections) == 2 and result['variants'] == expected['geometry_variants'], 'courtyard_face_previous_full_result_changed')
    return sections


def main():
    raw, _ = bounded(PRIVATE / 'runs/paldea-violet-academy-courtyard-collision-01/child.log', 64 * 1024)
    require(sha256(raw).hexdigest() == PRIOR_SHA, 'courtyard_face_pinned_collider_report_changed')
    prior = json.loads(raw)
    entry, evidence = prior['exact_member'], prior['havok_structure']
    require(prior['catalogue_proves_exact_observed_owner'] is True and prior['decode_refusal'] is None
            and prior['canonical_path_candidate'] == PATH and prior['owner'] == OWNER
            and tuple(prior['paired_full_owner_interval']) == SPAN
            and entry['decoded_sha256'] == COLLIDER_SHA and evidence['sdk_tokens'] == ['20210100']
            and evidence['actual_shape_item_types'] == {'hknpCompressedMeshShape': 1}, 'courtyard_face_prior_typed_collider_changed')
    admitted_arrival()
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 16
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == SPAN, 'courtyard_face_pinned_owner_extent_changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        observed, payload, refusal = read_member(archive, OWNER, fnv(PATH), entry['decoded_size_declared'])
        require(refusal is None and observed == entry and archive.total_read == SPAN[1], 'courtyard_face_exact_collider_changed')
    sections = analyze(payload, evidence, budget)
    require(source_stamp(IMAGE) == stamp, 'courtyard_face_original_romfs_changed')
    print(json.dumps({'collider_sha256': COLLIDER_SHA, 'prior_collision_report_sha256': PRIOR_SHA, 'sections': sections,
                      'sentinel_or_inactive_primitive_semantics_verified': False, 'writer_gate_changed': False,
                      'payload_output_bytes': 0}, allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'courtyard_face_audit_failed': type(error).__name__, 'reason': reason}), flush=True)
        sys.exit(1)
