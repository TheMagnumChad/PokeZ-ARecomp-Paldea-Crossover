"""Check the immediate cloth neighbors of six verified Violet collar crossings."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache
import json
from math import dist
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from story_avatar_uniform_right_elbow_scope import result_for
from story_avatar_uniform_shoulder_clearance import EPS, difference, dot
from story_avatar_uniform_violet_collar_contact import surface_edges
from story_avatar_uniform_violet_collar_lip import boundary, lip_contact, transfer
from story_avatar_uniform_violet_collar_patch import authorized_cases, simulate


PRIOR = 'paldea-story-avatar-uniform-violet-collar-lip-01'
PRIOR_SHA = 'b5845d1aebe23cfc4e41343f8d8b42ca3d6e44fb3f9712081f5f9806c3dd2ea4'


def edges(face):
    return zip(face, (*face[1:], face[0]), strict=True)


def adjacent_boundary(ordinal, triangles, occurrences):
    crossed = set(triangles[ordinal])
    candidates = {}
    for a, b in edges(triangles[ordinal]):
        shared = occurrences.get(tuple(sorted((a, b))), ())
        if len(shared) != 2 or (ordinal, a, b) not in shared:
            continue
        (neighbor, start, end), = (row for row in shared if row != (ordinal, a, b))
        if neighbor == ordinal or (start, end) != (b, a):
            continue
        for u, v in edges(triangles[neighbor]):
            pair = tuple(sorted((u, v)))
            if crossed.intersection(pair) and len(occurrences.get(pair, ())) == 1:
                candidates[pair] = neighbor
    return candidates


def check(context, prior):
    faces, original, fitted = (context[k] for k in ('faces', 'original', 'fitted'))
    cases = tuple(ordinal for ordinal, _ in context['cases'])
    if len(set(cases)) != 6 or prior['exact_crossed_face_outcomes'] != {'no_unique_garment_boundary_edge_on_crossed_face': 6}:
        raise ValueError('The six sealed collar cases did not reproduce')
    triangles = [tuple(original[i] for i in face) for face in faces]
    cloth = [(triangle, None, set()) for triangle in triangles]
    occurrences = surface_edges(cloth)
    _, loops, membership = boundary(cloth)
    skins = (context['violet_skin'], context['native_skin'])
    skin_boundaries = tuple(map(boundary, skins))

    @cache
    def contact(title, index):
        point = (original, fitted)[title][index]
        return lip_contact(point, skins[title], skin_boundaries[title])[1]

    exact_lips = []
    for title, key in enumerate(('reached_original_violet_skin_lips', 'reached_native_skin_lips')):
        hits = Counter(touch[2] for ordinal in cases for i in faces[ordinal] if (touch := contact(title, i)) is not None)
        reached = [{'vertices': skin_boundaries[title][1][loop][0], 'observed_contacts': count} for loop, count in hits.items()]
        if reached != prior[key] or len(hits) != 1:
            raise ValueError('The reached skin lip topology changed')
        exact_lips.append(next(iter(hits)))

    counts, eligible = Counter(), []
    for ordinal in cases:
        local = adjacent_boundary(ordinal, triangles, occurrences)
        counts['edge_sharing_incident_boundary_candidates'] += len(local)
        for (u, v), neighbor in sorted(local.items()):
            if not loops[membership[u]][1] or membership[u] != membership[v]:
                continue
            a, b = (faces[neighbor][triangles[neighbor].index(p)] for p in (u, v))
            if any(context['weld_groups'][i] in context['protected_welds'] for i in (a, b)):
                continue
            old = [contact(0, i) for i in (a, b)]
            new = [contact(1, i) for i in (a, b)]
            if any(touch is None or touch[2] != loop for pair, loop in zip((old, new), exact_lips, strict=True) for touch in pair):
                continue
            if dot(difference(old[1][0], old[0][0]), difference(new[1][0], new[0][0])) <= EPS * EPS:
                continue
            # Keep the prior one-edge contact bound, using the actual local garment edge in each title.
            if any(dist(points[i], touch[0]) > dist(points[a], points[b])
                   for points, pair in ((original, old), (fitted, new)) for i, touch in zip((a, b), pair, strict=True)):
                continue
            targets = {i: transfer(original[i], source, destination)
                       for i, source, destination in zip((a, b), old, new, strict=True)}
            if all(point is not None for point in targets.values()):
                eligible.append((ordinal, targets))
    candidate = None
    if len(eligible) == 1:
        status, candidate = simulate(context, *eligible[0])
    else:
        status = 'no_unique_one_hop_lip_match'
    return {'exact_crossed_faces': len(cases), **counts, 'eligible_lip_matches': len(eligible),
            'status': status, 'first_independent_measured_correction': candidate}


def self_test():
    a, b, c, d = (0., 0., 0.), (1., 0., 0.), (0., 1., 0.), (0., -1., 0.)
    triangles = [(a, b, c), (b, a, d)]
    occurrences = surface_edges([(triangle, None, set()) for triangle in triangles])
    assert adjacent_boundary(0, triangles, occurrences) == {tuple(sorted(edge)): 1 for edge in ((a, d), (b, d))}
    for triangles in ([(a, b, c), (a, b, d)], [(a, b, c), (b, a, d), (b, a, (1., -1., 0.))]):
        occurrences = surface_edges([(triangle, None, set()) for triangle in triangles])
        assert not adjacent_boundary(0, triangles, occurrences)
    print('Exact edge-sharing adjacency passes; wrong winding and nonmanifold edges withhold.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        prior = result_for(PRIOR, PRIOR_SHA)
        result = check(authorized_cases(), prior)
        print(json.dumps({'kind': 'violet_collar_adjacent_lip_preflight', 'prior_lip_sha256': PRIOR_SHA,
                          **result, 'posed_runtime_fit_verified': False, 'payloads_written': 0}, allow_nan=False), flush=True)
