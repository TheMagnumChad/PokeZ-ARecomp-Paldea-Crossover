"""Test the two exact skin lips around their verified neck-to-head bind axis."""

from argparse import ArgumentParser
from collections import Counter
import json
from math import atan2, dist, fsum, hypot, isfinite, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from story_avatar_pose_candidates import multiply
from story_avatar_uniform_right_elbow_scope import result_for
from story_avatar_uniform_shoulder_clearance import EPS, cross, difference, dot, unit
from story_avatar_uniform_sleeve_weighted_refit import BIND, BIND_SHA, RESIDUAL_LIMIT, checked_transforms, model_bind
from story_avatar_uniform_violet_collar_lip import boundary, lip_contact
from story_avatar_uniform_violet_collar_patch import authorized_cases


LIP = 'paldea-story-avatar-uniform-violet-collar-lip-01'
LIP_SHA = 'b5845d1aebe23cfc4e41343f8d8b42ca3d6e44fb3f9712081f5f9806c3dd2ea4'
ADJACENT = 'paldea-story-avatar-uniform-violet-collar-adjacent-01'
ADJACENT_SHA = 'fc3d0d762c10f356cce92c3dbf9ea1f02a099bf83cefba4ca560b3ffda1b2225'


def directed_ring(edge_rows, width):
    successor = dict(edge_rows)
    ends = {b for _, b in edge_rows}
    if len(edge_rows) != width or len(successor) != width or ends != successor.keys():
        return None
    # Traversal start serves only to verify one stock winding cycle.
    start = current = min(successor)
    ring = []
    for _ in range(width):
        ring.append(current)
        current = successor[current]
    return ring if current == start and len(set(ring)) == width else None


def exact_ring(context, title, prior, width):
    skin, points = (context[key] for key in (('violet_skin', 'original') if title == 'violet' else ('native_skin', 'fitted')))
    topology = boundary(skin)
    edges, components, membership = topology
    faces = context['faces']
    hits = Counter()
    for ordinal, _ in context['cases']:
        for index in faces[ordinal]:
            if (touch := lip_contact(points[index], skin, topology)[1]) is not None:
                hits[touch[2]] += 1
    if len(hits) != 1:
        raise ValueError('The previously reached skin lip is no longer unique')
    (loop, count), = hits.items()
    if components[loop] != (width, True) or prior != [{'vertices': width, 'observed_contacts': count}]:
        raise ValueError('The released skin lip size, closure or contact count changed')
    return directed_ring([(a, b) for _, a, b in edges.values() if membership[a] == loop], width)


def neck_frame(rows):
    _, inverse = rows['neck']
    head_in_neck = multiply(inverse, rows['head'][0])
    axis = unit(tuple(head_in_neck[i][3] for i in range(3)))
    if axis is None or not all(map(isfinite, axis)):
        return inverse, None
    local_x = (1., 0., 0.)
    reference = difference(local_x, tuple(axis[0] * v for v in axis))
    if hypot(*reference) <= RESIDUAL_LIMIT:
        return inverse, None
    horizontal = unit(reference)
    return inverse, (axis, horizontal, cross(axis, horizontal))


def radial_winding(points):
    if len(points) < 3 or not all(isfinite(value) for row in points for value in row):
        return None
    turns = []
    for a, b in zip(points, (*points[1:], points[0]), strict=True):
        determinant = a[0] * b[1] - a[1] * b[0]
        # The strict edge-line distance also refuses a degenerate angular segment.
        if abs(determinant) <= EPS * dist(a, b):
            return None
        turns.append(atan2(determinant, dot(a, b)))
    total = fsum(turns)
    direction = 1 if total > 0 else -1
    return direction if all(direction * angle > 0 for angle in turns) and abs(abs(total) - tau) <= EPS else None


def check_ring(ring, inverse, basis):
    if ring is None or basis is None:
        return None
    _, horizontal, vertical = basis
    local = [tuple(dot(row, (*point, 1.)) for row in inverse[:3]) for point in ring]
    return radial_winding([(dot(point, horizontal), dot(point, vertical)) for point in local])


def probe():
    adjacent = result_for(ADJACENT, ADJACENT_SHA)
    lip = result_for(LIP, LIP_SHA)
    if (adjacent['prior_lip_sha256'] != LIP_SHA or adjacent['exact_crossed_faces'] != 6
            or adjacent['edge_sharing_incident_boundary_candidates'] != 0):
        raise ValueError('Expected the exact six cases with no adjacent garment boundary')
    context = authorized_cases()
    selected = {'violet': {}, 'za': {}}
    expected = result_for(BIND, BIND_SHA)
    if expected['both_cloth_palettes_ready_for_weighted_geometry_holdout'] is not True or model_bind(neck=True, selected=selected) != expected:
        raise ValueError('The verified paired p0 skeleton bind did not reproduce')
    checked_transforms(selected, context['joint_ids'])

    report, axes = {}, {}
    for title, prior_key, width in (('violet', 'reached_original_violet_skin_lips', 10), ('za', 'reached_native_skin_lips', 24)):
        ring = exact_ring(context, title, lip[prior_key], width)
        inverse, basis = neck_frame(selected[title])
        winding = check_ring(ring, inverse, basis)
        report[title] = {'verified_lip_vertices': width, 'one_stock_directed_cycle': ring is not None,
                         'single_valued_positive_radius': winding is not None, 'stock_radial_winding': winding}
        if basis is not None:
            axes[title] = basis[0]
    delta = dist(axes['violet'], axes['za']) if len(axes) == 2 else None
    shared_axis = delta is not None and delta <= RESIDUAL_LIMIT
    matched = (shared_axis and report['violet']['single_valued_positive_radius']
               and report['violet']['stock_radial_winding'] == report['za']['stock_radial_winding'])
    return {'kind': 'violet_collar_neck_bind_radial_preflight', 'prior_lip_sha256': LIP_SHA,
            'paired_model_bind_sha256': BIND_SHA, 'prior_adjacency_sha256': ADJACENT_SHA,
            'axis_semantics': 'neck_to_head_bind_joint_centers', 'azimuth_reference': 'neck_local_positive_x_projected',
            'local_unit_axis_disagreement': delta, 'shared_neck_axis_within_existing_bind_precision': shared_axis,
            'titles': report, 'same_winding_radial_correspondence_candidate': matched, 'payloads_written': 0}


def self_test():
    from story_avatar_pose_candidates import IDENTITY

    square = [(1., 1.), (-1., 1.), (-1., -1.), (1., -1.)]
    assert radial_winding(square) == 1 and radial_winding(square[::-1]) == -1
    assert radial_winding([(x + 3., y) for x, y in square]) is None
    assert radial_winding(square * 2) is None
    assert radial_winding([square[i] for i in (0, 2, 1, 3)]) is None
    assert directed_ring([(0, 1), (1, 2), (2, 0)], 3) == [0, 1, 2]
    assert directed_ring([(0, 1), (1, 0), (2, 3), (3, 2)], 4) is None
    head = IDENTITY[:2] + ((0., 0., 1., 2.),) + IDENTITY[3:]
    inverse, basis = neck_frame({'neck': (IDENTITY, IDENTITY), 'head': (head, IDENTITY)})
    assert check_ring([(x, y, .125 * x) for x, y in square], inverse, basis) == 1
    print('Synthetic stock winding, single-turn, missing axis enclosure and split cycles verified.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
