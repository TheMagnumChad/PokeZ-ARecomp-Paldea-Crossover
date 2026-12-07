"""Measure the exact first original incident-edge guard without changing it."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from math import dist
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from story_avatar_uniform_right_elbow_scope import result_for
from story_avatar_uniform_violet_collar_inverse_fit import MATH_SHA
from story_avatar_uniform_shoulder_clearance import EPS


FIT = 'paldea-story-avatar-uniform-violet-collar-inverse-fit-01'
FIT_SHA = 'ad27e1f5ee228d39f3ebcc85272567acb39915f8c668285ded07ea53bb54f54f'
SOURCE = Path(__file__).with_name('story_avatar_uniform_violet_collar_inverse_fit.py')
SOURCE_SHA = '0df2545995410e7fa9d402acb18ee29be07c0013dee347147244d8d1a19e571c'
COMPILE = "    exec(compile(code, str(SOURCE), 'exec'), scope)\n"
SITE = "        if dist(base[i], point) > limit + EPS:\n            return 'position_change_exceeds_incident_original_edge', None\n"


def measure(source, base, faces, welds, cases, group, index, point, limit):
    in_cases, all_edges = {}, {}
    for ordinal, face in enumerate(faces):
        if all(welds[i] != group for i in face):
            continue
        for a, b in zip(face, (*face[1:], face[0]), strict=True):
            if welds[a] != group and welds[b] != group:
                continue
            edge = tuple(sorted((source[a], source[b])))
            length = dist(*edge)
            all_edges[edge] = length
            if ordinal in cases:
                in_cases[edge] = length

    displacement = dist(base[index], point)
    if welds[index] != group or not in_cases or max(in_cases.values()) != limit or not displacement > limit + EPS or limit <= 0:
        raise ValueError('The first fitted weld and exact original edge gate did not reproduce')
    widest = max(all_edges.values())
    return {'weld_root_record_ordinal': group, 'weld_member_count': sum(v == group for v in welds.values()),
            'full_measured_target_displacement': displacement, 'original_case_edge_lengths': sorted(in_cases.values()),
            'guard_case_edge_limit': limit, 'target_over_guard_edge_factor': displacement / limit,
            'original_one_ring_edge_count': len(all_edges), 'original_one_ring_longest_edge': widest,
            'target_over_whole_one_ring_longest_edge_factor': displacement / widest,
            'target_at_least_ten_times_case_edge_limit': displacement >= 10 * limit,
            'target_at_least_ten_times_whole_one_ring_longest_edge': displacement >= 10 * widest}


def instrumented():
    raw = SOURCE.read_bytes()
    if len(raw) > 32 << 10 or sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError('The exact released inverse-fit source changed')
    code = raw.decode('utf-8').replace('\r\n', '\n')
    if code.count(COMPILE) != 1:
        raise ValueError('The exact inverse-fit scope construction changed')
    observed = []

    def attach(fit_code, scope):
        if fit_code.count(SITE) != 1:
            raise ValueError('The exact original physical edge refusal site changed')

        def record(*args):
            observed.append(measure(*args))

        scope['record_edge_refusal'] = record
        first, old_return = SITE.splitlines(keepends=True)
        site = first + '            record_edge_refusal(source, base, faces, welds, cases, group, i, point, limit)\n' + old_return
        return fit_code.replace(SITE, site, 1)

    scope = {'__name__': 'private_violet_collar_edge_refusal', '__file__': str(SOURCE), 'attach': attach}
    exec(compile(code.replace(COMPILE, "    exec(compile(attach(code, scope), str(SOURCE), 'exec'), scope)\n", 1),
                 str(SOURCE), 'exec'), scope)
    return scope, observed


def probe():
    prior = result_for(FIT, FIT_SHA)
    if (prior['status'] != 'position_change_exceeds_incident_original_edge' or prior['fit_candidate'] is not None
            or prior['roundtrip_math_sha256'] != MATH_SHA or prior['round_trip_outcomes'] != {'nearest_rounded_passed': 8}):
        raise ValueError('The exact released collar edge refusal changed')
    scope, observed = instrumented()
    if scope['probe']() != prior or len(observed) != 1:
        raise ValueError('The original fit refusal and exactly one guarded weld did not reproduce')
    return {'kind': 'violet_collar_first_incident_edge_refusal', 'prior_inverse_fit_sha256': FIT_SHA,
            'first_refused_weld': observed[0], 'original_fit_refusal_reproduced': True, 'payloads_written': 0}


def self_test():
    scope, observed = instrumented()
    fit, _ = scope['variant']()
    assert callable(fit['candidate']) and not observed
    original = {0: (0., 0., 0.), 1: (3., 0., 0.), 2: (0., 4., 0.), 3: (0., -20., 0.)}
    faces, welds, target = [(0, 1, 2), (1, 0, 3)], dict(enumerate(range(4))), (0., 40., 0.)
    args = original, original, faces, welds, {0}, 0, 0, target
    checked = measure(*args, 4.)
    assert checked['original_case_edge_lengths'] == [3., 4.]
    assert checked['target_over_guard_edge_factor'] == 10. and checked['target_over_whole_one_ring_longest_edge_factor'] == 2.
    assert checked['target_at_least_ten_times_case_edge_limit'] and not checked['target_at_least_ten_times_whole_one_ring_longest_edge']
    fit['fitted_position'] = lambda *_: target
    fixture = {'original': original, 'fitted': original, 'faces': faces, 'weld_groups': welds,
               'cases': [(0, ())], 'protected_welds': set()}
    assert fit['candidate'](fixture, {}) == ('position_change_exceeds_incident_original_edge', None)
    assert observed == [checked]
    try:
        measure(*args, 20.)
    except ValueError:
        pass
    else:
        raise AssertionError('An unrelated one-ring edge was accepted as the original guard')
    print('Exact sealed refusal injection, case-edge length and wider one-ring classification passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
