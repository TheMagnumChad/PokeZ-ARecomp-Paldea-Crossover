"""Explain the six exact Violet collar contact refusals and measure any valid surface tie."""

from collections import Counter, defaultdict
import json
from math import dist

from story_avatar_uniform_violet_collar_patch import authorized_cases, derive, nearest_contact, simulate, skin_graph
from story_avatar_uniform_shoulder_clearance import EPS, difference, dot
from story_avatar_uniform_right_elbow_scope import result_for


PRIOR = 'paldea-story-avatar-uniform-violet-collar-patch-01'
PRIOR_SHA = 'b0cc48dc4af4f04581b2fb638236d0a12fbda2a44d36da18152c076950ce6902'


def surface_edges(skins):
    edges = defaultdict(list)
    for i, (triangle, _, _) in enumerate(skins):
        for a, b in zip(triangle, (*triangle[1:], triangle[0]), strict=True):
            if a == b:
                continue
            edges[tuple(sorted((a, b)))].append((i, a, b))
    return edges


def edge_class(anchor, faces, edges):
    boundaries, shared, nonmanifold = 0, 0, 0
    for (a, b), owners in edges.items():
        if not any(i in faces for i, _, _ in owners):
            continue
        vector = difference(b, a)
        t = min(1., max(0., dot(difference(anchor, a), vector) / dot(vector, vector)))
        nearest = tuple(p + t * w for p, w in zip(a, vector, strict=True))
        if dist(anchor, nearest) > EPS:
            continue
        if len(owners) == 1:
            boundaries += 1
        elif len(owners) == 2 and owners[0][1:] == tuple(reversed(owners[1][1:])):
            shared += 1
        else:
            nonmanifold += 1
    if nonmanifold:
        return 'ambiguous_or_nonmanifold_edge'
    if boundaries:
        return 'original_open_surface_edge'
    return 'paired_surface_edge' if shared else 'face_interior'


def checked_contact(point, rows, graph, edges, roots, distal):
    observations = []
    nearest_contact(point, rows, graph, observe=lambda *info: observations.append(info))
    if not observations:
        return None, ('no_skin_faces',), 'unknown', False
    (anchor, tied, distinct, axis, distant), = observations
    weights = [rows[i][2] for i in sorted(tied)]
    blockers = []
    if distinct:
        blockers.append('distinct_nearest_surface_points')
    if any(not active & roots for active in weights):
        blockers.append('nearest_face_has_no_collar_joint_lane')
    if any(active & distal for active in weights):
        blockers.append('nearest_face_has_protected_distal_lane')
    if axis is None:
        blockers.append('nearest_surface_normals_incoherent_or_degenerate')
    if distant:
        blockers.append('distance_beyond_previous_single_edge_cap')
    surface = 'unknown' if distinct else edge_class(anchor, tied, edges)
    offset = difference(point, anchor)
    normal = None if axis is None else dot(offset, axis)
    perpendicular = axis is not None and dist(offset, tuple(normal * x for x in axis)) <= EPS
    if surface == 'ambiguous_or_nonmanifold_edge':
        blockers.append('projected_contact_on_ambiguous_surface_edge')
    if not perpendicular:
        blockers.append('nearest_contact_has_no_exact_orthogonal_surface_projection')
    # The earlier radius is unnecessary when the same collar skin actually supports a perpendicular projection.
    cap = 'distance_beyond_previous_single_edge_cap'
    candidate = (anchor, axis, tied) if not blockers or blockers == [cap] else None
    return candidate, tuple(blockers), surface, perpendicular


def audit(context):
    source, target = context['violet_skin'], context['native_skin']
    roots, distal = context['roots'], context['distal']
    source_graph, target_graph = [skin_graph(rows, roots, distal) for rows in (source, target)]
    source_edges, target_edges = map(surface_edges, (source, target))
    blocker_counts, surface_counts = ({title: Counter() for title in ('violet', 'za')} for _ in range(2))
    outcomes, accepted = Counter(), []
    original_lip_without_projection = 0
    for ordinal, crossings in context['cases']:
        face = context['faces'][ordinal]
        pair = []
        original_rule_refused = False
        for title, vertices, skins, graph, edges in (
            ('violet', context['original'], source, source_graph, source_edges),
            ('za', context['fitted'], target, target_graph, target_edges),
        ):
            contacts = []
            for i in face:
                contact, blockers, surface, perpendicular = checked_contact(vertices[i], skins, graph, edges, roots, distal)
                contacts.append(contact)
                surface_counts[title][surface] += 1
                blocker_counts[title].update(blockers)
                original_rule_refused |= any(key in blockers for key in ('distinct_nearest_surface_points',
                    'nearest_face_has_no_collar_joint_lane', 'nearest_face_has_protected_distal_lane',
                    'nearest_surface_normals_incoherent_or_degenerate', 'distance_beyond_previous_single_edge_cap'))
                original_lip_without_projection += title == 'violet' and surface == 'original_open_surface_edge' and not perpendicular
            pair.append(contacts)
        if not original_rule_refused:
            raise ValueError('The exact prior nearest-contact refusal did not reproduce')
        if any(contact is None for row in pair for contact in row):
            outcomes['unresolved_or_tangential_skin_contact'] += 1
            continue
        crossed = {i for i, (points, _, _) in enumerate(target) if points in crossings}
        status, proposal = derive(face, context['original'], context['fitted'], source, target,
                                  source_graph, target_graph, crossed, contacts=pair)
        if proposal is not None:
            status, measured = simulate(context, ordinal, proposal)
            if measured is not None:
                accepted.append(measured)
        outcomes[status] += 1
    return {'per_title_failed_contact_predicate_counts': {title: dict(counts) for title, counts in blocker_counts.items()},
            'per_title_nearest_surface_counts': {title: dict(counts) for title, counts in surface_counts.items()},
            'original_violet_open_lip_contacts_without_orthogonal_skin_surface': original_lip_without_projection,
            'bounded_case_outcomes': dict(outcomes), 'first_independent_measured_correction': accepted[0] if accepted else None}


def probe():
    prior = result_for(PRIOR, PRIOR_SHA)
    if (prior['exact_unprotected_collar_cases'] != 6 or prior['outcomes'] != {'no_unique_same_region_nearest_contact': 6}
            or prior['first_independent_measured_correction'] is not None):
        raise ValueError('Expected the exact six original nearest-contact refusals')
    return {'kind': 'violet_collar_exact_contact_predicates', 'connected_patch_refusal_sha256': PRIOR_SHA,
            **audit(authorized_cases()), 'posed_runtime_fit_verified': False, 'payloads_written': 0}


if __name__ == '__main__':
    print(json.dumps(probe(), allow_nan=False), flush=True)
