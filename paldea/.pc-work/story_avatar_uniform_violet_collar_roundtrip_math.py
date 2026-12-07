"""Explain the failed collar float32 neighborhood without selecting any new vertex."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from math import dist, fsum, hypot
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from story_avatar_uniform_right_elbow_scope import result_for
from story_avatar_uniform_shoulder_clearance import EPS, cross, difference, dot
from story_avatar_uniform_shorts_refit import XYZ
from story_avatar_uniform_violet_collar_radial_fit import clearance, cross2, direction, lip_sample, profile_coords
from story_avatar_uniform_violet_collar_radial_refusal import SOURCE, SOURCE_SHA
from story_avatar_uniform_violet_collar_radial_ulp import REFUSAL_SHA, ROUND_TRIP, neighborhood, representable


ULP = 'paldea-story-avatar-uniform-violet-collar-radial-ulp-01'
ULP_SHA = '361058f30656e4e5d8ccce057aabe12c9c4fe820866896a12eef855438cb5f85'
ULP_SOURCE = '9e39ecf574a9be7fd4eae7a3da266803dd096fc8bade5a96d49bb3b70d3fb4c3'


def residual(point, inverse, basis, profile, ray, desired):
    local = profile_coords(point, inverse, basis)
    current_ray = direction(local)
    sample = lip_sample(profile, current_ray) if current_ray is not None else None
    return {'azimuth_unit_chord': dist(current_ray, ray) if current_ray is not None else None,
            'signed_clearance_distance': dist(clearance(local, sample), desired) if sample is not None else None}


def inside_limit(value):
    return value is not None and value <= EPS


def profile_span(profile, ray, radius):
    """Necessary XY distance and axial height bounds for the two original guards."""
    for a, b in zip(profile, (*profile[1:], profile[0]), strict=True):
        c0, c1 = cross2(ray, a), cross2(ray, b)
        # The entire permitted unit-ray chord ball must stay on this edge.
        if c0 >= -EPS * hypot(*a[:2]) or c1 <= EPS * hypot(*b[:2]):
            continue
        dx, dy, dz = difference(b, a)
        lateral_length = hypot(dx, dy)
        d_min = c1 - c0 - EPS * lateral_length
        if d_min <= 0:
            return None
        lip_radius, _ = lip_sample(profile, ray)
        # t changes by -cross(ray_delta, a+t0*edge) / cross(ray, edge).
        t_bound = EPS * lip_radius / d_min
        return EPS * (1. + radius) + lateral_length * t_bound, EPS + abs(dz) * t_bound
    return None


def interval(inverse, basis, profile, ray, radius, height, center):
    axis, horizontal, vertical = basis
    mapped = [tuple(dot(row, column) for column in zip(*inverse[:3], strict=True))
              for row in (horizontal, vertical, axis)]
    a, b, c = zip(*(row[:3] for row in mapped), strict=True)
    adjugate = (cross(b, c), cross(c, a), cross(a, b))
    determinant = dot(a, adjugate[0])
    if abs(determinant) <= EPS:
        raise ValueError('The expected nonsingular profile frame changed')
    back = [tuple(x / determinant for x in row) for row in adjugate]
    ideal = (radius * ray[0], radius * ray[1], height)
    displacement = tuple(target - row[3] for target, row in zip(ideal, mapped, strict=True))
    world_anchor = tuple(dot(row, displacement) for row in back)
    span = profile_span(profile, ray, radius)
    metrics = {'companion_solved_anchor_profile_error': dist(profile_coords(world_anchor, inverse, basis), ideal)}
    if span is not None:
        half_widths = [hypot(*row[:2]) * span[0] + abs(row[2]) * span[1] for row in back]
        margins = []
        for coordinate, width, rounded in zip(world_anchor, half_widths, center, strict=True):
            local = neighborhood(rounded)
            lo = min(neighborhood(min(local)))
            hi = max(neighborhood(max(local)))
            margins.extend((coordinate - width - lo, hi - coordinate - width))
        metrics.update({'necessary_interval_max_half_width_model_units': max(half_widths),
                        'analytic_margin_to_nearest_omitted_float32_plane': min(margins)})
    return metrics


def analyze(point, radius, height, inverse, basis, profile, ray, desired, passes, outcomes):
    attempts = []

    def observe(candidate):
        current = residual(candidate, inverse, basis, profile, ray, desired)
        accepted = bool(passes(candidate))
        if accepted != all(inside_limit(value) for value in current.values()):
            raise ValueError('The independent residuals disagree with an exact original guard')
        attempts.append(current)
        return accepted

    selected = representable(point, observe, outcomes)
    if selected is not None:
        return selected, None
    center = XYZ.unpack(XYZ.pack(*point))
    half_steps = [.5 * max(abs(other - value) for other in neighborhood(value)) for value in center]
    _, horizontal, vertical = basis
    tangent = tuple(ray[0] * v - ray[1] * u for u, v in zip(horizontal, vertical, strict=True))
    linear_columns = zip(*(row[:3] for row in inverse[:3]), strict=True)
    tangent_bound = fsum(abs(dot(tangent, column)) * step for column, step in zip(linear_columns, half_steps, strict=True))
    return None, {'unrounded': residual(point, inverse, basis, profile, ray, desired),
                  'nearest_float32': attempts[0], 'existing_float32_points_checked': len(attempts),
                  'existing_points_passing_azimuth': sum(inside_limit(row['azimuth_unit_chord']) for row in attempts),
                  'existing_points_passing_clearance': sum(inside_limit(row['signed_clearance_distance']) for row in attempts),
                  'azimuth_tangent_budget_local_units': radius * EPS,
                  'rounding_cell_projected_tangent_bound_local_units': tangent_bound,
                  **interval(inverse, basis, profile, ray, radius, height, center)}


def probe():
    prior = result_for(ULP, ULP_SHA)
    if (prior['prior_refusal_sha256'] != REFUSAL_SHA or prior['fit_candidate'] is not None
            or prior['round_trip_outcomes'] != {'no_neighbor_passed_both_original_guards': 1}):
        raise ValueError('Expected the released first-weld one-ULP refusal')
    if sha256(Path(__file__).with_name('story_avatar_uniform_violet_collar_radial_ulp.py').read_bytes()).hexdigest() != ULP_SOURCE:
        raise ValueError('The exact one-ULP selector changed')
    raw = SOURCE.read_bytes()
    if sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError('The exact original fit source changed')
    code = raw.decode('utf-8').replace('\r\n', '\n')
    if code.count(ROUND_TRIP) != 1:
        raise ValueError('The exact fit round trip changed')
    checks = ROUND_TRIP.splitlines(keepends=True)[1:-1]
    replacement = ('    def passes(candidate):\n' + ''.join('    ' + line for line in checks) + '        return True\n'
                   '    return audit(world_point, radius, height, target_inverse, target_basis, target_profile, target_ray, desired, passes)\n')
    outcomes, metrics = Counter(), []

    def audit(*args):
        point, detail = analyze(*args, outcomes)
        if detail is not None:
            metrics.append(detail)
        return point

    scope = {'__name__': 'private_collar_roundtrip_math', '__file__': str(SOURCE), 'audit': audit}
    exec(compile(code.replace(ROUND_TRIP, replacement, 1), str(SOURCE), 'exec'), scope)
    result = scope['probe']()
    expected = {key: prior[key] for key in result} | {'kind': 'violet_collar_radial_clearance_fit_in_memory'}
    if result != expected or outcomes != prior['round_trip_outcomes'] or len(metrics) != 1:
        raise ValueError('The original result and exact first-weld refusal did not reproduce')
    return {'kind': 'violet_collar_first_weld_roundtrip_math', 'prior_one_ulp_sha256': ULP_SHA,
            'existing_limits': {'azimuth_unit_chord': EPS, 'signed_clearance_distance': EPS},
            'first_weld': metrics[0], 'physical_fit_guards_reached': False, 'payloads_written': 0}


def self_test():
    from story_avatar_pose_candidates import IDENTITY

    basis = ((0., 0., 1.), (1., 0., 0.), (0., 1., 0.))
    lip = [(1., 1., 1.), (-1., 1., 1.), (-1., -1., 1.), (1., -1., 1.)]
    assert profile_span(lip, (1., 0.), 1.25) is not None
    diagonal = 1. / hypot(1., 1.)
    assert profile_span(lip, (diagonal, diagonal), 1.25) is None
    position, desired = (1.25, 0., 1.125), (.25, .125)
    assert all(value == 0 for value in residual(position, IDENTITY, basis, lip, (1., 0.), desired).values())
    row = interval(IDENTITY, basis, lip, (1., 0.), 1.25, 1.125, position)
    assert row['companion_solved_anchor_profile_error'] == 0
    assert row['analytic_margin_to_nearest_omitted_float32_plane'] < 0
    shifted = ((1., 0., 0., .125), *IDENTITY[1:])
    assert residual(position, shifted, basis, lip, (1., 0.), desired)['signed_clearance_distance'] == .125
    assert interval(shifted, basis, lip, (1., 0.), 1.25, 1.125, position)['companion_solved_anchor_profile_error'] == 0
    rotated = ((0., -1., 0., .125), (1., 0., 0., -.5), (0., 0., .5, 1.), IDENTITY[3])
    assert interval(rotated, basis, lip, (1., 0.), 1.25, 1.125, position)['companion_solved_anchor_profile_error'] == 0
    args = shifted, basis, lip, (1., 0.), desired
    selected, failure = analyze(position, 1.25, 1.125, *args,
                                lambda p: all(inside_limit(v) for v in residual(p, *args).values()), Counter())
    assert selected is None and failure['existing_float32_points_checked'] == 27
    assert failure['existing_points_passing_azimuth'] > 0 and failure['existing_points_passing_clearance'] == 0
    print('Unrounded frame error, strict single-edge interval and off-neighborhood controls passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
