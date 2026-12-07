"""Test a local neckline correction at the exact Violet and native open skin perimeters."""

from collections import Counter, defaultdict
import json
from math import dist

from story_avatar_uniform_native_skin_pilot import SKIN_ROW
from story_avatar_uniform_right_elbow_scope import result_for
from story_avatar_uniform_shorts_refit import XYZ
from story_avatar_uniform_shoulder_clearance import EPS, cross, difference, dot, unit
from story_avatar_uniform_violet_collar_contact import surface_edges
from story_avatar_uniform_violet_collar_patch import authorized_cases, nearest_contact, simulate
from story_avatar_uniform_violet_shoulder_clearance import plane_normal


PRIOR = 'paldea-story-avatar-uniform-violet-collar-contact-01'
PRIOR_SHA = '28edd686fe75bca041f51c5e3c541a4f62b0459079ba20a92493b6515f1ed03f'


def boundary(rows):
    edges = {edge: occurrences[0] for edge, occurrences in surface_edges(rows).items() if len(occurrences) == 1}
    adjacent = defaultdict(set)
    for a, b in edges:
        adjacent[a].add(b)
        adjacent[b].add(a)
    components, membership = [], {}
    for point in sorted(adjacent):
        if point in membership:
            continue
        frontier = [point]
        component = set()
        while frontier:
            current = frontier.pop()
            if current in component:
                continue
            component.add(current)
            frontier.extend(adjacent[current] - component)
        membership.update(dict.fromkeys(component, len(components)))
        closed = len(component) >= 3 and all(len(adjacent[item]) == 2 for item in component)
        components.append((len(component), closed))
    return edges, components, membership


def lip_contact(point, rows, topology):
    edges, components, membership = topology
    witness = []
    nearest_contact(point, rows, {}, observe=lambda *info: witness.append(info))
    if not witness:
        return 'no_skin_surface', None, set()
    (anchor, ties, distinct, _, _), = witness
    roles = set().union(*(rows[i][2] for i in ties))
    if distinct:
        return 'distinct_nearest_skin_surface_points', None, roles
    matching = []
    for face, a, b in edges.values():
        if face not in ties:
            continue
        direction = difference(b, a)
        progress = dot(difference(anchor, a), direction) / dot(direction, direction)
        nearest = tuple(x + min(1., max(0., progress)) * v for x, v in zip(a, direction, strict=True))
        if dist(nearest, anchor) <= EPS:
            matching.append((face, direction, progress, membership[a]))
    if not matching:
        return 'no_open_boundary_at_nearest_point', None, roles
    if len(matching) > 2 or len({row[3] for row in matching}) != 1:
        return 'contact_at_multiple_open_edges', None, roles
    number = matching[0][3]
    if not components[number][1]:
        return 'visible_skin_boundary_not_closed', None, roles
    axes = [plane_normal(rows[face][0]) for face, *_ in matching]
    tangents = [unit(direction) for _, direction, _, _ in matching]
    if not all((*axes, *tangents)):
        return 'incoherent_skin_edge_frame', None, roles
    status = 'one_closed_skin_lip_edge'
    if len(matching) == 2:
        ends = sorted(progress for _, _, progress, _ in matching)
        if (abs(ends[0]) > EPS or abs(ends[1] - 1) > EPS or dot(*tangents) <= 0 or dot(*axes) <= 0):
            return 'contact_at_multiple_open_edges', None, roles
        status = 'one_coherent_closed_skin_lip_vertex'
    tangent, axis = [unit(tuple(sum(values) for values in zip(*vectors))) for vectors in (tangents, axes)]
    if not (transverse := unit(cross(axis, tangent))) or not (orthogonal_axis := unit(cross(tangent, transverse))):
        return 'incoherent_skin_edge_frame', None, roles
    return status, (anchor, (tangent, transverse, orthogonal_axis), number), roles


def transfer(point, original, native):
    old, old_axes, _ = original
    new, new_axes, _ = native
    if any(dot(a, b) <= 0 for a, b in zip(old_axes, new_axes, strict=True)):
        return None
    offset = difference(point, old)
    values = [dot(offset, axis) for axis in old_axes]
    return XYZ.unpack(XYZ.pack(*(p + sum(value * axis[i] for value, axis in zip(values, new_axes, strict=True))
                                for i, p in enumerate(new))))


def audit(context, ids):
    original, fitted, faces = (context[key] for key in ('original', 'fitted', 'faces'))
    cloth = [(tuple(original[i] for i in face), None, set()) for face in faces]
    cloth_edges, cloth_components, cloth_membership = boundary(cloth)
    violet, native = context['violet_skin'], context['native_skin']
    violet_topology, native_topology = map(boundary, (violet, native))
    source_loops, target_loops = (topology[1] for topology in (violet_topology, native_topology))
    contacts_by_title = {title: Counter() for title in ('violet', 'za')}
    loop_hits = {title: Counter() for title in ('violet', 'za')}
    native_lanes, outcomes = Counter(), Counter()
    names = {v: k for k, v in ids.items()}
    accepted = []
    for ordinal, _ in context['cases']:
        face = faces[ordinal]
        exact_edges = [pair for pair in ((face[0], face[1]), (face[1], face[2]), (face[2], face[0]))
                       if tuple(sorted(original[i] for i in pair)) in cloth_edges]
        contacts = {}
        for i in face:
            contacts[i] = []
            for title, point, rows, topology in (('violet', original[i], violet, violet_topology),
                                                ('za', fitted[i], native, native_topology)):
                status, witness, lanes = lip_contact(point, rows, topology)
                contacts_by_title[title][status] += 1
                if witness is not None:
                    loop_hits[title][witness[2]] += 1
                if title == 'za':
                    native_lanes.update(names.get(key, 'not_in_mapped_cloth_palette') for key in lanes)
                contacts[i].append(witness)
        if len(exact_edges) != 1:
            outcomes['no_unique_garment_boundary_edge_on_crossed_face'] += 1
            continue
        a, b = exact_edges[0]
        if not cloth_components[cloth_membership[original[a]]][1]:
            outcomes['crossed_garment_boundary_not_closed'] += 1
            continue
        old_a, new_a = contacts[a]
        old_b, new_b = contacts[b]
        if (any(touch is None for touch in (old_a, new_a, old_b, new_b)) or old_a[2] != old_b[2] or new_a[2] != new_b[2]
                or dot(difference(old_b[0], old_a[0]), difference(new_b[0], new_a[0])) <= EPS * EPS):
            outcomes['no_two_corresponding_ordered_original_and_native_lip_contacts'] += 1
            continue
        fitted_a, fitted_b = transfer(original[a], old_a, new_a), transfer(original[b], old_b, new_b)
        if fitted_a is None or fitted_b is None:
            outcomes['original_native_boundary_frames_disagree'] += 1
            continue
        status, measured = simulate(context, ordinal, {a: fitted_a, b: fitted_b})
        if measured is not None:
            accepted.append(measured)
        outcomes[status] += 1
    return {'nearest_open_lip_roles_by_title': {title: dict(counts) for title, counts in contacts_by_title.items()},
            'reached_original_violet_skin_lips': [{'vertices': source_loops[index][0], 'observed_contacts': count}
                                                  for index, count in sorted(loop_hits['violet'].items())],
            'reached_native_skin_lips': [{'vertices': target_loops[index][0], 'observed_contacts': count}
                                         for index, count in sorted(loop_hits['za'].items())],
            'native_skin_nearest_face_joint_lane_occurrences': dict(native_lanes),
            'exact_current_native_skin_role': {'model_mesh_row': SKIN_ROW.decode('ascii'), 'material': 'upperbody_skin',
                                               'indexed_vertices': 246, 'triangle_corners': 936},
            'exact_crossed_face_outcomes': dict(outcomes), 'first_independent_measured_boundary_correction': accepted[0] if accepted else None}


def probe():
    prior = result_for(PRIOR, PRIOR_SHA)
    if (prior['original_violet_open_lip_contacts_without_orthogonal_skin_surface'] != 10
            or prior['per_title_failed_contact_predicate_counts']['za']['nearest_face_has_no_collar_joint_lane'] != 18
            or prior['first_independent_measured_correction'] is not None):
        raise ValueError('Expected the exact original open lip and failed native collar face predicate')
    context = authorized_cases()
    return {'kind': 'violet_local_neckline_skin_lip_correction', 'prior_contact_sha256': PRIOR_SHA,
            **audit(context, context['joint_ids']), 'payloads_written': 0, 'posed_fit_or_separate_neck_model_verified': False}


if __name__ == '__main__':
    print(json.dumps(probe(), allow_nan=False), flush=True)
