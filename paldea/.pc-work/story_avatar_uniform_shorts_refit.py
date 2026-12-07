"""Measure a masked shorts refit in memory using only the proved hips and thigh binds."""

from collections import Counter
from math import dist, hypot, isfinite
import struct

from story_avatar_pose_candidates import IDENTITY, multiply
from story_avatar_uniform_calf_sections import HEM, contours, ring_relation, section
from story_avatar_uniform_right_arm_bind import RESIDUAL_LIMIT, identity_residual
from story_avatar_uniform_shorts_bind import HIP_AND_THIGHS, JOINTS, checked_binds
from story_avatar_uniform_trace import pinned
from story_avatar_uniform_violet_right_arm_bind import nonsingular_affine
from violet_scene_house_mesh_bounds_probe import normal
from za_native_trace_packs import PRIVATE


SCOPE_RUN = 'paldea-story-avatar-uniform-hem-weight-scope-01'
SCOPE_SHA = '5d2d91b5751f0849de775dcf1b0891dc3a9f1c390485dac6fa1d8fad0f56921f'
SIDES = ('negative_x', 'positive_x')
XYZ = struct.Struct('<3f')


def paired_transforms(selected):
    if set(selected) != {'za', 'violet'} or any(set(rows) != set(HIP_AND_THIGHS) for rows in selected.values()):
        raise ValueError('Expected only the three independently selected joints in both titles')
    if any(identity_residual(world, inverse) > RESIDUAL_LIMIT for rows in selected.values()
           for world, inverse in rows.values()):
        raise ValueError('Selected world and inverse are inconsistent')
    transforms = {JOINTS[name][1]: multiply(selected['za'][name][0], selected['violet'][name][1]) for name in HIP_AND_THIGHS}
    if any(not nonsingular_affine(matrix) for matrix in transforms.values()):
        raise ValueError('Selected cross-title joint map is singular or nonfinite')
    return transforms


def move_points(points, lanes, transforms):
    if points.keys() != lanes.keys() or any(not active or not all(0 < weight <= 65535 for weight in active.values())
                                          or not 65534 <= sum(active.values()) <= 65536 for active in lanes.values()):
        raise ValueError('Expected complete positive original U16 influences for every indexed vertex')
    eligible = {i for i, active in lanes.items() if active.keys() <= transforms.keys()}
    result = points.copy()
    for i in sorted(eligible):
        source = points[i]
        weight_sum = sum(lanes[i].values())
        homogeneous = (*source, 1.)
        target = tuple(sum(weight * sum(value * component for value, component in zip(
            transforms[raw][axis], homogeneous, strict=True)) for raw, weight in lanes[i].items()) / weight_sum
                       for axis in range(3))
        if not all(isfinite(v) and abs(v) < 500 for v in target):
            raise ValueError('Mapped position exceeds the existing finite vertex bound')
        rounded = XYZ.unpack(XYZ.pack(*target))
        if rounded != source:
            result[i] = rounded
    changed = {i for i in points if result[i] != points[i]}
    return result, {'eligible_vertices': len(eligible), 'changed_vertices': len(changed),
                    'unsupported_vertices_untouched': len(points) - len(eligible),
                    'maximum_position_delta': max((dist(points[i], result[i]) for i in changed), default=0.)}


def geometry_pair(indices, points, fitted):
    before, after = [], []
    counts = Counter(original_degenerate=0, refit_degenerate=0, introduced_degenerate=0, refit_no_longer_degenerate=0)
    for offset in range(0, len(indices), 3):
        corners = indices[offset:offset + 3]
        first, second = (tuple(values[i] for i in corners) for values in (points, fitted))
        old_degenerate, new_degenerate = (hypot(*normal(*face)) <= 1e-10 for face in (first, second))
        counts['original_degenerate'] += old_degenerate
        counts['refit_degenerate'] += new_degenerate
        counts['introduced_degenerate'] += new_degenerate and not old_degenerate
        counts['refit_no_longer_degenerate'] += old_degenerate and not new_degenerate
        if not old_degenerate:
            before.append(first)
        if not new_degenerate:
            after.append(second)
    return before, after, dict(counts)


def compare_samples(skin, before, after, spans, budget):
    baseline, refit, transitions = ({side: Counter() for side in SIDES} for _ in range(3))
    after_events = {point[1] for face in after for point in face}
    for lo, hi in spans:
        budget.check()
        y = (lo + hi) / 2
        native = section(skin, y)
        source = section({HEM: before}, y)
        fitted = None if y in after_events else section({HEM: after}, y)
        for side in SIDES:
            skin_rings, skin_open = contours(native[side])
            old_rings, old_open = contours(source[side])
            if len(skin_rings) != 1 or len(old_rings) != 1 or skin_open or old_open or any(
                    shape['crosses_midline'] for shape in (native, source)):
                raise ValueError('Exact admitted bilateral baseline no longer reproduces at this sample')
            skin_ring = skin_rings[0][0]
            first = ring_relation(skin_ring, old_rings[0][0])
            if fitted is None:
                second = 'exact_refit_vertex_y_event'
            elif fitted['crosses_midline']:
                second = 'refit_crosses_midline'
            else:
                rings, open_nodes = contours(fitted[side])
                if len(rings) == 1 and not open_nodes:
                    second = ring_relation(skin_ring, rings[0][0])
                else:
                    second = 'refit_missing_ring' if not fitted[side] else 'refit_open_or_multiple_rings'
            baseline[side][first] += 1
            refit[side][second] += 1
            transitions[side][f'{first} -> {second}'] += 1
    return {side: {'baseline': baseline[side], 'refit': refit[side], 'relation_transitions': transitions[side]}
            for side in SIDES}


def preflight(scope, bind, skin, index, points, lanes, samples, budget, *, fitted_positions=None):
    admitted = pinned(PRIVATE / 'runs' / SCOPE_RUN / 'child.log', SCOPE_SHA)
    if (scope != admitted or len(samples) != 97 or scope['total_indexed_donor_vertices'] != 424
            or scope['weighted_ring_scope']['complete_bilateral_comparable_slabs'] != len(samples)
            or scope['weighted_ring_scope']['all_complete_bilateral_comparisons_eligible'] is not True):
        raise ValueError('Recomputed exact 97-sample bilateral weight scope does not match the sealed report')
    selected = {'za': {}, 'violet': {}}
    if checked_binds(budget, selected=selected) != bind:
        raise ValueError('Recomputed absolute bind evidence differs from the sealed report')
    transforms = paired_transforms(selected)
    fitted, moves = move_points(points, lanes, transforms)
    if moves['changed_vertices'] == 0 or moves['unsupported_vertices_untouched'] == 0:
        raise ValueError('Expected a genuine partial bound-joint refit of the exact original row')
    before, after, degenerate = geometry_pair(index, points, fitted)
    outcomes = compare_samples(skin, before, after, samples, budget)
    if fitted_positions is not None:
        fitted_positions.update(fitted)
    return {'kind': 'shorts_verified_hips_thighs_masked_refit_preflight', 'geometry_only': True,
            'weight_scope_receipt_sha256': SCOPE_SHA, 'bind_receipt_sha256': scope['bind_receipt_sha256'],
            'original_sample_heights_reused': len(samples), 'vertices': moves, 'degenerate_triangles': degenerate,
            'leg_containment_and_crossing': outcomes, 'runtime_visibility_or_pose_verified': False, 'payloads_written': 0}


def self_test():
    points = {0: (-1., .5, 0.), 1: (1., .5, 0.), 2: (1., .5, 1.)}
    weights = {0: {62: 32768, 63: 32767}, 1: {62: 65535}, 2: {62: 65534, 1: 1}}
    model = {name: (IDENTITY, IDENTITY) for name in HIP_AND_THIGHS}
    identical, stats = move_points(points, weights, paired_transforms({'za': model, 'violet': model}))
    assert identical == points and stats['changed_vertices'] == 0 and stats['unsupported_vertices_untouched'] == 1
    translated = ((*IDENTITY[0][:3], 2.), *IDENTITY[1:])
    inverse = ((*IDENTITY[0][:3], -2.), *IDENTITY[1:])
    za = model | {'hips': (translated, inverse)}
    moved, stats = move_points(points, weights, paired_transforms({'za': za, 'violet': model}))
    assert stats['changed_vertices'] == 2 and moved[1] == (3., .5, 0.) and moved[2] is points[2]
    assert moved[0][0] == XYZ.unpack(XYZ.pack(1. / 65535, .5, 0.))[0]
    try:
        paired_transforms({'za': za | {'hips': (translated, IDENTITY)}, 'violet': model})
    except ValueError:
        pass
    else:
        raise AssertionError('A swapped or mismatched same-title inverse was accepted')
    print('Synthetic stock identity, partially supported position mask, weighted blend, and swapped inverse refusal passed')
