"""Check a measured mirrored two-segment sleeve map under the original weights."""

from collections import Counter
import json
from math import fsum, hypot
import struct
import sys

from story_avatar_native_lwb_body_probe import DESTINATION_RUN, DESTINATION_SHA
from story_avatar_uniform_skin_order import ROWS
from story_avatar_uniform_sleeve_binding import admission, clothed_layouts
from story_avatar_uniform_sleeve_geometry import SIDES, centre, difference, dot, reflect, samples_by_part, unit
from story_avatar_uniform_tops_pilot import TOP_RUN, TOP_SHA
from story_avatar_uniform_trace import pinned
from violet_scene_dependencies import _Budget
from za_native_trace_packs import PRIVATE


GEOMETRY_RUN = 'paldea-story-avatar-uniform-sleeve-geometry-01'
GEOMETRY_SHA = '22d509d55b634cc20cee6d4248afe03b7c4edfb2bd8d14569163cea379a9c861'
FAILED_RUN = 'paldea-story-avatar-uniform-sleeve-fit-preflight-01'
FAILED_SHA = '63db069fdfe2bf24894f15ae6828053c65b681bbdadcd35ea265bc6b0d8931bf'
LANDMARKS = ('upper', 'elbow', 'distal_skin')
DISTAL = ('arm_02', 'arm_02_sub', 'arm_02_roll', 'hand', 'hand_roll')
LIMB = ('shoulder', 'arm_01', 'arm_01_roll', *DISTAL)
TORSO = ('hips', 'spine_01', 'spine_02', 'spine_03', 'neck', 'head')


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def scale(v, factor):
    return tuple(factor * x for x in v)


def cross(a, b):
    return tuple(a[i] * b[j] - a[j] * b[i] for i, j in ((1, 2), (2, 0), (0, 1)))


def distance(a, b):
    return hypot(*difference(a, b))


def shortest_arc(source, target):
    axis = cross(source, target)
    dot_plus_one = 1 + dot(source, target)
    if dot_plus_one < 1e-7:
        raise ValueError('Antiparallel measured sleeve axes do not define one shortest arc')

    def rotate(v):
        first = cross(axis, v)
        return add(v, add(first, scale(cross(axis, first), 1 / dot_plus_one)))

    return rotate


def segment_map(source, target):
    axes = [unit(difference(row[-1], row[0])) for row in (source, target)]
    if not all(axes):
        raise ValueError('Expected two nonzero measured arm lengths')
    extents = [[dot(axis, difference(p, row[0])) for p in row] for row, axis in zip((source, target), axes)]
    if not all(0 < row[1] < row[2] for row in extents):
        raise ValueError('Measured elbow is outside its positive longitudinal arm span')
    rotate = shortest_arc(*axes)

    def project(p):
        if source == target:
            return p
        t = dot(axes[0], difference(p, source[0]))
        i = int(t > extents[0][1])
        f = (t - extents[0][i]) / (extents[0][i + 1] - extents[0][i])
        centers = [add(row[i], scale(difference(row[i + 1], row[i]), f)) for row in (source, target)]
        return add(centers[1], rotate(difference(p, centers[0])))

    return project, [((extents[1][i + 1] - extents[1][i]) / (extents[0][i + 1] - extents[0][i])) for i in (0, 1)]


def controls(fold, side):
    return tuple(tuple(fold['centres'][f'{side}_{name}']['centre_xyz']) for name in LANDMARKS)


def mirror(fold):
    a, b = (controls(fold, side)[0] for side in SIDES)
    middle = scale(add(a, b), .5)
    normal = unit(difference(a, b))
    if normal is None:
        raise ValueError('Expected a measured bilateral shoulder plane')
    return lambda point: add(middle, reflect(difference(point, middle), normal))


def bilateral(row, plane):
    return tuple(scale(add(a, plane(b)), .5) for a, b in zip(*(controls(row, side) for side in SIDES)))


def mirrored_maps(source, target):
    source_plane, target_plane = map(mirror, (source, target))
    left, ratios = segment_map(bilateral(source, source_plane), bilateral(target, target_plane))

    def right(p):
        return p if source == target else target_plane(left(source_plane(p)))

    return {'left': left, 'right': right}, ratios


def projected_position(point, lanes, arms, torso, waist_y, maps):
    if point[1] <= waist_y or any(key in torso for key, _ in lanes):
        return point
    mass = sum(value for _, value in lanes)
    output = point
    for side in SIDES:
        part = sum(value for key, value in lanes if key in arms[side])
        if part:
            moved = maps[side](point)
            if moved != point:
                output = add(output, scale(difference(moved, point), part / mass))
    return output


def fit_offset(rows, normal):
    # Reflecting a displacement preserves its tangential component and flips its normal one.
    # Fit those two independent coefficients under the actual original per-vertex arm masses.
    tangent_norm = fsum((a + b)**2 for a, b, _ in rows)
    normal_norm = fsum((a - b)**2 for a, b, _ in rows)
    if min(tangent_norm, normal_norm) < 1e-10:
        return None
    tangent = tuple(fsum((a + b) * (v[i] - dot(v, normal) * normal[i]) for a, b, v in rows) / tangent_norm
                    for i in range(3))
    perpendicular = fsum((a - b) * dot(v, normal) for a, b, v in rows) / normal_norm
    return add(tangent, scale(normal, perpendicular))


def proximal_fit(source, target, training, groups, arms, torso, waist_y, maps):
    source_plane = mirror(source)
    start, _, end = bilateral(source, source_plane)
    direction = unit(difference(end, start))
    span = distance(start, end)
    a, b = (controls(target, side)[0] for side in SIDES)
    normal = unit(difference(a, b))

    def fade(point):
        return max(0., min(1., 1. - dot(difference(point, start), direction) / span))

    def coefficients(point, lanes):
        if point[1] <= waist_y or any(key in torso for key, _ in lanes):
            return 0., 0.
        mass = sum(weight for _, weight in lanes)
        return tuple(fade(p) * sum(w for k, w in lanes if k in arms[side]) / mass
                     for side, p in zip(SIDES, (point, source_plane(point)))) if mass else (0., 0.)

    train = [(fold, projected_position(point, lanes, arms, torso, waist_y, maps), lanes, coefficients(point, lanes))
             for fold, point, lanes in training]
    rows = []
    for side in SIDES:
        for group, expected in zip(groups[side][:2], controls(target, side)[:2]):
            found = centre((row[:3] for row in train), group)
            if found is None:
                return maps, None
            # Use landmark weights from this training fold only. The held fold never enters this fit.
            weights = [sum(w for k, w in lanes if k in group) for _, _, lanes, _ in train]
            effective = tuple(fsum(w * row[3][i] for w, row in zip(weights, train)) / sum(weights) for i in (0, 1))
            rows.append((*effective, difference(expected, found['centre_xyz'])))
    delta = fit_offset(rows, normal)
    if delta is None:
        return maps, None

    def left(point):
        return add(maps['left'](point), scale(delta, fade(point)))

    def right(point):
        return add(maps['right'](point), scale(reflect(delta, normal), fade(source_plane(point))))

    return {'left': left, 'right': right}, delta


def assess(geometry, stock_samples, samples, ids, waist_y, *, fit_proximal=False):
    stock, donor = (geometry[k] for k in ('stock', 'donor'))
    arms = {side: {ids[f'{side}_{name}'] for name in LIMB} for side in SIDES}
    torso = {ids[name] for name in TORSO}
    groups = {side: ({ids[f'{side}_arm_01']}, {ids[f'{side}_arm_02']},
                     {ids[f'{side}_{name}'] for name in DISTAL}) for side in SIDES}
    bounds = {side: [distance(a, b) + distance(c, d) for a, b, c, d in zip(
        *(controls(row, side) for row in (*stock, *donor)))] for side in SIDES}
    max_error = {side: [0., 0., 0.] for side in SIDES}
    regimes, movement = [], Counter()
    stock_identity, _ = mirrored_maps(stock[0], stock[0])
    for part in stock_samples.values():
        for _, point, lanes in part:
            identity = projected_position(point, lanes, arms, torso, waist_y, stock_identity)
            if struct.pack('<3f', *identity) != struct.pack('<3f', *point):
                raise ValueError('Same-rig identity changed an exact stock point')
    for i in range(2):
        for j in range(2):
            maps, ratios = mirrored_maps(donor[i], stock[j])
            offset = None
            if fit_proximal:
                training = (row for row in samples['cloth'] if row[0] == i)
                maps, offset = proximal_fit(donor[i], stock[j], training, groups, arms, torso, waist_y, maps)
            projected = {}
            for role, part in samples.items():
                projected[role] = []
                for fold, point, lanes in part:
                    if fold == i:
                        continue
                    p = projected_position(point, lanes, arms, torso, waist_y, maps)
                    projected[role].append((fold, p, lanes))
                    movement[role] += p != point
            folds = {}
            for side in SIDES:
                coords = [centre(projected[role], group) for role, group in zip(('cloth', 'cloth', 'skin'), groups[side])]
                if any(row is None for row in coords):
                    raise ValueError('Held weighted landmarks lack an exact selected triangle group')
                errors = [distance(row['centre_xyz'], actual) for row, actual in zip(coords, controls(stock[1 - j], side))]
                folds[side] = errors
                max_error[side] = [max(a, b) for a, b in zip(max_error[side], errors)]
            regimes.append({'donor_training_fold': i, 'stock_training_fold': j, 'projected_longitudinal_ratios': ratios,
                            'held_errors_by_side': folds})
            if fit_proximal:
                regimes[-1]['left_offset_xyz_mirrored_on_right'] = offset
    failures = [{'side': side, 'landmark': name, 'max_error': error, 'combined_fold_variation': bound}
                for side in SIDES for name, error, bound in zip(LANDMARKS, max_error[side], bounds[side]) if error > bound]
    result = {'kind': 'mirrored_weighted_sleeve_position_preflight', 'source_geometry_receipt_sha256': GEOMETRY_SHA,
            'stock_to_same_stock_f32_identity': True, 'tested_folds': regimes, 'held_failures': failures,
            'held_max_error_by_side': max_error, 'existing_fold_variation_by_side': bounds,
            'candidate_passed': not failures and movement['cloth'] > 0, 'evaluations_with_predicted_movement': dict(movement),
            'distal_skin_prediction_is_holdout_only': True, 'game_archive_opens': 0, 'positions_written': 0}
    if fit_proximal:
        result['prior_fit_receipt_sha256'] = FAILED_SHA
        result['candidate_passed'] &= all(row['left_offset_xyz_mirrored_on_right'] is not None for row in regimes)
    return result


def main(*, fit_proximal=False):
    geometry = pinned(PRIVATE / 'runs' / GEOMETRY_RUN / 'child.log', GEOMETRY_SHA)
    if (geometry['kind'] != 'original_weighted_sleeve_geometry_comparison' or geometry['positions_written'] != 0
            or not geometry['cloth_axis']['raw_model_directions_distinguished_in_both_sides']
            or not geometry['upper_cloth_to_exposed_distal_skin_axis']['raw_model_directions_distinguished_in_both_sides']):
        raise ValueError('Expected the actual held bilateral sleeve and skin geometry evidence')
    destination = pinned(PRIVATE / 'runs' / DESTINATION_RUN / 'child.log', DESTINATION_SHA)['rows'][ROWS[1]]
    ids = {row['joint_name']: row['za_raw_id'] for row in destination['joints']}
    if destination['all_active_lanes_have_exact_destination'] is not True or len(set(ids.values())) != 22:
        raise ValueError('Expected exact mapped limb and torso lane identities')
    _, proof, _ = admission()
    (_, stock), (_, donor) = clothed_layouts(proof, _Budget())
    waist_y = pinned(PRIVATE / 'runs' / TOP_RUN / 'child.log', TOP_SHA)['shorts_extent_xyz'][1][1]
    result = assess(geometry, dict(samples_by_part(stock)), dict(samples_by_part(donor)), ids, waist_y, fit_proximal=fit_proximal)
    if fit_proximal:
        previous = pinned(PRIVATE / 'runs' / FAILED_RUN / 'child.log', FAILED_SHA)
        if (previous['source_geometry_receipt_sha256'] != GEOMETRY_SHA or previous['candidate_passed'] is not False
                or previous['existing_fold_variation_by_side'] != result['existing_fold_variation_by_side']
                or previous['evaluations_with_predicted_movement'] != result['evaluations_with_predicted_movement']
                or {(row['side'], row['landmark']) for row in previous['held_failures']}
                != {('left', 'upper'), ('right', 'upper'), ('right', 'elbow')}):
            raise ValueError('Expected the original gates and exact prior protected-sleeve failure')
    print(json.dumps(result, allow_nan=False), flush=True)


def self_test():
    source = ((0., 0., 0.), (2., 0., 0.), (4., 0., 0.))
    target = ((0., 0., 0.), (0., 1., 0.), (0., 1.5, 0.))
    mapping, ratios = segment_map(source, target)
    assert ratios == [.5, .25] and all(distance(mapping(s), t) < 1e-12 for s, t in zip(source, target))
    p = (2., .5, -.25)
    assert distance(mapping(p), target[1]) == distance(p, source[1])
    identity, _ = segment_map(source, source)
    assert struct.pack('<3f', *identity((-0., 2., 3.))) == struct.pack('<3f', -0., 2., 3.)
    maps, arms, torso = {'left': mapping, 'right': mapping}, {'left': {2}, 'right': {3}}, {1}
    assert projected_position(p, ((1, 1), (2, 65534)), arms, torso, 0., maps) is p
    assert projected_position(p, ((2, 65535),), arms, torso, .5, maps) is p
    assert projected_position(p, ((2, 65535),), arms, torso, 0., maps) == mapping(p)
    assert fit_offset(((1., 0., (2., 3., 4.)), (0., .5, (-1., 1.5, 2.))), (1., 0., 0.)) == (2., 3., 4.)
    assert fit_offset(((0., 0., (1., 2., 3.)),), (1., 0., 0.)) is None
    print('Synthetic longitudinal spans, cross-section, identity and torso/waist bytes passed')


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        self_test()
    elif sys.argv[1:] in ([], ['--fit-proximal']):
        main(fit_proximal=bool(sys.argv[1:]))
    else:
        raise SystemExit('Unexpected argument')
