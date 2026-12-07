"""Test one in-memory collar clearance transfer after exact radial admission."""

from argparse import ArgumentParser
from collections import defaultdict
import json
from math import dist, hypot, isfinite
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from story_avatar_uniform_right_elbow_scope import result_for
from story_avatar_uniform_shorts_refit import XYZ
from story_avatar_uniform_violet_collar_patch import MAX_AFFECTED, authorized_cases, simulate
from story_avatar_uniform_violet_collar_radial import (
    ADJACENT_SHA, BIND, BIND_SHA, EPS, LIP, LIP_SHA, checked_transforms, dot, exact_ring, model_bind, neck_frame, radial_winding,
)
from story_avatar_uniform_violet_shoulder_clearance import intersections


RADIAL = 'paldea-story-avatar-uniform-violet-collar-radial-01'
RADIAL_SHA = 'd5a5c2ecd5f1bb7c090a6185e3fdd7edbb474821a73868ec817e54c4ff36e87f'


def cross2(a, b):
    return a[0] * b[1] - a[1] * b[0]


def direction(point):
    radius = hypot(*point[:2])
    return (point[0] / radius, point[1] / radius) if radius > EPS else None


def profile_coords(point, inverse, basis):
    local = tuple(dot(row, (*point, 1.)) for row in inverse[:3])
    axis, horizontal, vertical = basis
    return dot(local, horizontal), dot(local, vertical), dot(local, axis)


def lip_sample(profile, ray):
    samples = []
    for a, b in zip(profile, (*profile[1:], profile[0]), strict=True):
        c0, c1 = (cross2(ray, p) for p in (a, b))
        if c0 <= 0 < c1:  # Positive winding and half-open edges give one vertex owner.
            t = -c0 / (c1 - c0)
            local = tuple(x + t * (y - x) for x, y in zip(a, b, strict=True))
            r = dot(ray, local[:2])
            if r > EPS:
                samples.append((r, local[2]))
    return samples[0] if len(samples) == 1 else None


def clearance(point, lip):
    return hypot(*point[:2]) - lip[0], point[2] - lip[1]


def fitted_position(original, fitted, frames):
    source_inverse, source_basis, source_profile, _ = frames['violet']
    target_inverse, target_basis, target_profile, world = frames['za']
    source = profile_coords(original, source_inverse, source_basis)
    target = profile_coords(fitted, target_inverse, target_basis)
    source_ray, target_ray = direction(source), direction(target)
    if source_ray is None or target_ray is None:
        return None
    source_lip, target_lip = lip_sample(source_profile, source_ray), lip_sample(target_profile, target_ray)
    if source_lip is None or target_lip is None:
        return None
    desired = clearance(source, source_lip)
    radius, height = (a + b for a, b in zip(target_lip, desired, strict=True))
    if radius <= EPS or not all(map(isfinite, (radius, height))):
        return None
    axis, horizontal, vertical = target_basis
    local = tuple(radius * (target_ray[0] * x + target_ray[1] * y) + height * z
                  for x, y, z in zip(horizontal, vertical, axis, strict=True))
    world_point = tuple(dot(row, (*local, 1.)) for row in world[:3])
    if not all(map(isfinite, world_point)):
        return None
    candidate = XYZ.unpack(XYZ.pack(*world_point))
    actual = profile_coords(candidate, target_inverse, target_basis)
    ray = direction(actual)
    if ray is None or dist(ray, target_ray) > EPS:
        return None
    actual_lip = lip_sample(target_profile, ray)
    if actual_lip is None or dist(clearance(actual, actual_lip), desired) > EPS:
        return None
    return candidate


def preserves_order(faces, before, after, inverse, basis):
    directions = [{i: direction(profile_coords(points[i], inverse, basis))
                   for face in faces for i in face} for points in (before, after)]
    if any(ray is None for rays in directions for ray in rays.values()):
        return False
    for face in faces:
        for i, j in zip(face, (*face[1:], face[0]), strict=True):
            old, new = (cross2(rays[i], rays[j]) for rays in directions)
            if (abs(old) <= EPS and abs(new) > EPS) or (abs(old) > EPS and (old * new <= 0 or abs(new) <= EPS)):
                return False
    return True


def candidate(context, frames):
    source, base, faces, welds = (context[key] for key in ('original', 'fitted', 'faces', 'weld_groups'))
    cases = {ordinal for ordinal, _ in context['cases']}
    members = defaultdict(list)
    for index, group in welds.items():
        members[group].append(index)
    reach = defaultdict(float)
    for ordinal in cases:
        face = faces[ordinal]
        for i, j in zip(face, (*face[1:], face[0]), strict=True):
            length = dist(source[i], source[j])
            for group in (welds[i], welds[j]):
                reach[group] = max(reach[group], length)
    if set(reach) & context['protected_welds']:
        return 'protected_weld_hits_exact_scope', None

    targets = {}
    for group, limit in sorted(reach.items()):
        i = members[group][0]
        if any(XYZ.pack(*source[j]) != XYZ.pack(*source[i]) or XYZ.pack(*base[j]) != XYZ.pack(*base[i])
               for j in members[group]):
            return 'split_original_or_fitted_weld', None
        point = fitted_position(source[i], base[i], frames)
        if point is None:
            return 'ambiguous_ray_or_clearance_and_azimuth_not_preserved', None
        if dist(base[i], point) > limit + EPS:
            return 'position_change_exceeds_incident_original_edge', None
        if XYZ.pack(*point) != XYZ.pack(*base[i]):
            targets[i] = point
    changed = {j: point for i, point in targets.items() for j in members[welds[i]]}
    touched = {i for i, face in enumerate(faces) if changed.keys() & set(face)}
    if not cases <= touched or len(touched) > MAX_AFFECTED:
        return 'not_all_six_crossings_touched_or_existing_face_bound_exceeded', None
    after = base | changed
    if not preserves_order([faces[i] for i in sorted(touched)], base, after, *frames['za'][:2]):
        return 'affected_angular_order_changed', None

    status, measured = simulate(context, min(cases), targets)
    if measured is None:
        return status, None
    if measured['affected_faces'] != len(touched) or measured['changed_welded_vertex_records'] != len(changed):
        raise ValueError('The existing safety check disagrees with the exact fitted footprint')
    skin = context['native_skin']
    remaining = {i for i in touched if intersections(tuple(after[j] for j in faces[i]), skin)}
    if remaining & cases:
        return 'one_or_more_exact_original_crossings_remain', None
    return 'in_memory_candidate_merits_held_pose_replay', {
        'cleared_exact_crossings': len(cases), 'other_crossed_faces_remaining_in_affected_footprint': len(remaining),
        'affected_weld_groups': len(targets), 'affected_vertex_records': len(changed), 'affected_faces': len(touched),
        'maximum_position_delta': measured['maximum_position_delta'],
        'position_stream_sha256': measured['corrected_compact_position_stream_sha256'],
    }


def probe():
    prior = result_for(RADIAL, RADIAL_SHA)
    lip = result_for(LIP, LIP_SHA)
    if (prior['prior_lip_sha256'] != LIP_SHA or prior['prior_adjacency_sha256'] != ADJACENT_SHA
            or prior['paired_model_bind_sha256'] != BIND_SHA or prior['same_winding_radial_correspondence_candidate'] is not True):
        raise ValueError('Expected the exact released positive collar radial correspondence')
    context = authorized_cases()
    selected = {'violet': {}, 'za': {}}
    if model_bind(neck=True, selected=selected) != result_for(BIND, BIND_SHA):
        raise ValueError('The exact paired p0 bind did not reproduce')
    checked_transforms(selected, context['joint_ids'])

    frames = {}
    for title, key, width in (('violet', 'reached_original_violet_skin_lips', 10), ('za', 'reached_native_skin_lips', 24)):
        inverse, basis = neck_frame(selected[title])
        ring = exact_ring(context, title, lip[key], width)
        if not ring or not basis:
            raise ValueError('The exact directed lip and neck frame were expected')
        profile = [profile_coords(p, inverse, basis) for p in ring]
        if prior['titles'][title]['stock_radial_winding'] != 1 or radial_winding([row[:2] for row in profile]) != 1:
            raise ValueError('The exact stock positive winding changed')
        frames[title] = (inverse, basis, profile, selected[title]['neck'][0])
    if dist(frames['violet'][1][0], frames['za'][1][0]) != prior['local_unit_axis_disagreement']:
        raise ValueError('The released neck axis agreement changed')
    status, measured = candidate(context, frames)
    return {'kind': 'violet_collar_radial_clearance_fit_in_memory', 'released_radial_sha256': RADIAL_SHA,
            'status': status, 'fit_candidate': measured, 'posed_runtime_fit_verified': False, 'payloads_written': 0}


def self_test():
    from story_avatar_pose_candidates import IDENTITY

    basis = ((0., 0., 1.), (1., 0., 0.), (0., 1., 0.))
    profile = [(1., 1., 1.), (-1., 1., 1.), (-1., -1., 1.), (1., -1., 1.)]
    expanded = [(2 * x, 2 * y, z + .5) for x, y, z in profile]
    assert lip_sample(profile, (0., 1.)) == (1., 1.)
    ray = direction((1., 1., 0.))
    assert dist(lip_sample(profile, ray), (hypot(1., 1.), 1.)) < EPS
    frames = {'violet': (IDENTITY, basis, profile, IDENTITY), 'za': (IDENTITY, basis, expanded, IDENTITY)}
    assert fitted_position((1.25, 0., 1.125), (0., 1.25, 1.125), frames) == (0., 2.25, 1.625)
    assert fitted_position((0., 0., 1.), (0., 1., 1.), frames) is None
    points = {0: (1., 0., 0.), 1: (0., 1., 0.), 2: (-1., 0., 0.)}
    assert preserves_order([(0, 1, 2)], points, points | {0: (2., 0., 0.)}, IDENTITY, basis)
    assert not preserves_order([(0, 1, 2)], points, points | {1: (0., -1., 0.)}, IDENTITY, basis)
    print('Radial edge ownership, signed clearance transfer and stable fitted azimuth controls passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
