"""Test the exact cloth palette's model-space bind through the donor's two omitted spine translations."""

from argparse import ArgumentParser
from itertools import permutations
import json
from math import isfinite
from time import monotonic

from story_avatar_binding_probe import child_rows
from story_avatar_first_lod_stage import PROOFS
from story_avatar_native_lwb_body_probe import DESTINATION_RUN, DESTINATION_SHA
from story_avatar_pose_candidates import IDENTITY, local_matrix, multiply, ordered_parents
from story_avatar_rest_probe import audit, float_blocks
from story_avatar_uniform_arm_chain import SLEEVE_RUN, SLEEVE_SHA, TRIPLETS
from story_avatar_uniform_right_arm_bind import RESIDUAL_LIMIT, identity_residual, inline_columns
from story_avatar_uniform_right_elbow_scope import DONOR_RUN, DONOR_SHA, result_for
from story_avatar_uniform_shorts_bind import matrix_distance
from story_avatar_uniform_skin_order import ROWS, explicit_order
from story_avatar_uniform_sleeve_binding import BINDING_SHA
from story_avatar_uniform_sleeve_geometry import ARM_RUN, ARM_SHA
from story_avatar_uniform_trace import pinned
from story_avatar_uniform_violet_right_arm_bind import STOCK_RUN, STOCK_SHA, nonsingular_affine
from violet_scene_dependencies import _Budget, _Reader
from za_native_trace_packs import INPUT, PRIVATE


SHORTS_RUN = 'paldea-story-avatar-uniform-shorts-bind-01'
SHORTS_SHA = 'aac7a22466b9015e3efc12f0d83860cb653cabeec5902dca05c1720efff7ad52'
SPINES = ('spine_01', 'spine_02')
SLEEVE_PRIOR_JOB = 'paldea-story-avatar-uniform-sleeve-model-bind-01'
SLEEVE_PRIOR_SHA = '0fc789b2360f9de4c4d0b6e052c246ee03257c8222fd15614c347e343b85dec0'
AXES = tuple(permutations(range(3)))
USED_STOCK_POSES = (3540, 3780)


def with_model_bound_translation(linear, parent_inverse, child_inverse):
    product = multiply(linear, child_inverse)
    if max(abs(product[i][j] - parent_inverse[i][j]) for i in range(3) for j in range(3)) > RESIDUAL_LIMIT:
        return None
    # The last column is a derived candidate. Only the first three columns test independent local fields here.
    return tuple(linear[i][:3] + (parent_inverse[i][3] - product[i][3],) for i in range(3)) + (IDENTITY[3],)


def compose_chain(order, fields, inverses, convention, required, *, omissions):
    axes, degrees = convention
    worlds = {None: IDENTITY}
    derived = []
    fail = {}
    for name, parent in order:
        if parent not in worlds:
            fail[name] = 'ancestor_unavailable'
            continue
        values = fields[name]
        missing = set(TRIPLETS) - values.keys()
        if not missing:
            local = local_matrix(tuple(values[route] for route in TRIPLETS), (0, 1, 2), axes, degrees)
        elif name in omissions and missing == {TRIPLETS[2]} and name in inverses and parent in inverses:
            linear = local_matrix((values[TRIPLETS[0]], values[TRIPLETS[1]], (0., 0., 0.)), (0, 1, 2), axes, degrees)
            local = with_model_bound_translation(linear, inverses[parent], inverses[name])
            if local is None:
                fail[name] = 'explicit_scale_rotation_companion_relative_linear_mismatch'
                continue
            derived.append(name)
        else:
            fail[name] = 'missing_explicit_triplet_or_bound_parent'
            continue
        world = multiply(worlds[parent], local)
        if not nonsingular_affine(world) or any(not isfinite(value) for row in world for value in row):
            fail[name] = 'nonfinite_or_singular_joint_world'
            continue
        if name in required and name not in inverses:
            fail[name] = 'required_companion_absent_or_unsupported'
            continue
        if name in inverses and identity_residual(world, inverses[name]) > RESIDUAL_LIMIT:
            fail[name] = 'explicit_local_chain_and_companion_model_identity_mismatch'
            continue
        worlds[name] = world
    return worlds, derived, fail


def assess(order, fields, inverses, joints, *, omissions, selected=None):
    # Waist is composed through complete explicit TRS. Its companion anchors both spine candidates in model space.
    required = set(joints) | {'waist'}
    candidates, failures = [], []
    negatives = (SPINES, ('left_arm_01', 'right_arm_01'))
    if 'neck' in omissions:
        negatives += (('neck', 'head'),)
    for axes in AXES:
        for degrees in (False, True):
            convention = (axes, degrees)
            label = ''.join('XYZ'[axis] for axis in axes) + ('_degrees' if degrees else '_radians')
            worlds, derived, fail = compose_chain(order, fields, inverses, convention, required, omissions=omissions)
            if fail or set(derived) != set(omissions):
                failures.append((label, fail))
                continue
            bad = []
            for first, second in negatives:
                swapped = inverses | {first: inverses[second], second: inverses[first]}
                _, _, rejected = compose_chain(order, fields, swapped, convention, required, omissions=omissions)
                bad.append(bool(rejected))
            if not all(bad):
                failures.append((label, {'swapped_same_chain_or_bilateral_companions': 'unexpected_acceptance'}))
                continue
            candidates.append((label, worlds, derived))
    equivalent = bool(candidates) and all(matrix_distance(worlds[name], candidates[0][1][name]) <= RESIDUAL_LIMIT
                                          for _, worlds, _ in candidates for name in joints)
    if equivalent and selected is not None:
        selected.update({name: (candidates[0][1][name], inverses[name]) for name in joints})
    best = min(failures, key=lambda row: len(row[1]), default=(None, {}))
    result = {'full_chain_has_one_numerical_solution': equivalent, 'passing_conventions': [label for label, _, _ in candidates],
            'waist_absolute_anchor_and_both_negative_controls_pass': bool(candidates),
            'derived_spine_translation_joints': [name for name in candidates[0][2] if name in SPINES] if equivalent else [],
            'smallest_refusal': {'convention': best[0], 'by_joint_or_control': best[1]} if not candidates else None,
            'all_weighted_joints_verified': equivalent and all(name in candidates[0][1] for name in joints)}
    if 'neck' in omissions:
        result['neck_translation_derived_with_distal_control'] = equivalent and 'neck' in candidates[0][2]
    return result


def inspect(payload, names, budget, active, expected, *, donor, neck=False, selected=None):
    ids = explicit_order(payload, names, budget, companion_count=72 if donor else 76)
    by_name = {name: index for index, name in ids.items()}
    if {name: by_name.get(name) for name in active} != active:
        raise ValueError('The verified live donor cloth palette changed')
    root = _Reader(memoryview(payload), budget).root
    rows, companions = (child_rows(root, slot) for slot in (1, 2))
    parents = {}
    for name, row in zip(names, rows, strict=True):
        parent = row.scalar(4, 'i', -1)
        if not -1 <= parent < len(names):
            raise ValueError('A parent left the exact original p0 skeleton')
        parents[name] = None if parent < 0 else names[parent]
    if any(parents[name] != parent for name, parent in expected.items()):
        raise ValueError('The exact previously checked arm hierarchy changed')
    order = ordered_parents(parents)
    need = set(active)
    for name, parent in reversed(order):
        if name in need and parent is not None:
            need.add(parent)
    order = [(name, parent) for name, parent in order if name in need]
    by_row = dict(zip(names, rows, strict=True))
    fields = {name: {route: values for route, values in float_blocks(by_row[name])
                     if route in TRIPLETS and len(values) == 3} for name, _ in order}
    inverses = {}
    for name, _ in order:
        if name in by_name and (matrix := inline_columns(companions[by_name[name]])) is not None and nonsingular_affine(matrix):
            inverses[name] = matrix
    omissions = SPINES + ('neck',) if donor and neck else SPINES if donor else ()
    if 'neck' in omissions and not all(name in inverses and set(fields[name]) == set(TRIPLETS) for name in ('look', 'head')):
        raise ValueError('Expected complete original look/head controls for the omitted neck translation')
    result = assess(order, fields, inverses, active, omissions=omissions, selected=selected)
    return result | {'required_named_ancestor_count': len(order), 'present_four_column_companions': len(inverses),
                     'weighted_joints_missing_four_column_companion': sorted(active.keys() - inverses.keys()),
                     'explicit_triplet_omissions': {name: sorted(set(TRIPLETS) - values.keys())
                                                    for name, values in fields.items() if set(values) != set(TRIPLETS)}}


def probe(*, selected=None, neck=False):
    lower = result_for(SHORTS_RUN, SHORTS_SHA)
    stock = result_for(STOCK_RUN, STOCK_SHA)
    donor = result_for(DONOR_RUN, DONOR_SHA)
    chain = result_for(ARM_RUN, ARM_SHA)
    sleeve = result_for(SLEEVE_RUN, SLEEVE_SHA)
    if neck:
        previous = result_for(SLEEVE_PRIOR_JOB, SLEEVE_PRIOR_SHA)
        old = previous['titles']['violet']
        if (previous['both_cloth_palettes_ready_for_weighted_geometry_holdout'] is not False
                or previous['titles']['za']['all_weighted_joints_verified'] is not True
                or old['explicit_triplet_omissions'] != {name: [TRIPLETS[2]] for name in (*SPINES, 'neck')}
                or set(old['smallest_refusal']['by_joint_or_control']) != {'neck', 'look', 'head'}):
            raise ValueError('Expected the exact retained neck translation omission and its two distal controls')
    if (stock['layout_hypothesis_passed'] is not True or donor['relative_bind_hypothesis_passed'] is not True
            or donor['missing_explicit_chain_triplets'] != {name: [TRIPLETS[2]] for name in SPINES}
            or any(lower['titles'][title]['absolute_hips_and_thighs']['absolute_identity_and_swapped_negative_passed'] is not True
                   for title in ('violet', 'za'))):
        raise ValueError('The exact same-title relative and absolute companion controls changed')
    wardrobe = result_for(DESTINATION_RUN, DESTINATION_SHA)['rows'][ROWS[1]]
    active_ids = {title: {row['joint_name']: row[f'{title}_raw_id'] for row in wardrobe['joints']} for title in ('violet', 'za')}
    if (wardrobe['all_active_lanes_have_exact_destination'] is not True
            or any(len(ids) != 22 or len(set(ids.values())) != 22 for ids in active_ids.values())
            or set(active_ids['za'].values()) != set(sleeve['mapped_donor_cloth_palette']['cloth_active_ids'])):
        raise ValueError('Expected all 22 exact staged mapped cloth joints confirmed by the native skin comparison')
    skeletons = pinned(INPUT / PROOFS[1], BINDING_SHA)['titles']
    reports = {}
    budget = _Budget()
    budget.deadline = monotonic() + 20
    for title, path in (('violet', 'violet/extracted/v400/romfs/romfs.bin'), ('za', 'za/romfs.bin')):
        witness = skeletons[title]['skeleton']
        if any(witness[key] != lower['titles'][title][key] for key in ('archive_member', 'logical_path', 'native_encoded_member_coverage')):
            raise ValueError('The exact lower companion control did not use this same joint table')
        reports[title] = audit(INPUT / path, title, witness, budget, describe=lambda data, names, b: inspect(
            data, names, b, active_ids[title], chain['titles'][title]['parent_chain'], donor=title == 'violet', neck=neck,
            selected=selected[title] if selected is not None else None))
    result = {'kind': 'uniform_sleeve_exact_palette_model_bind_preflight', 'skeleton_members_read': 2,
            'weighted_cloth_joint_count': 22, 'existing_matched_native_capture_frames': list(USED_STOCK_POSES),
            'prior_right_arm_sha256': {'za': STOCK_SHA, 'violet': DONOR_SHA}, 'prior_lower_body_bind_sha256': SHORTS_SHA,
            'positions_written': 0, 'posed_fit_verified': False, 'titles': reports,
            'both_cloth_palettes_ready_for_weighted_geometry_holdout': all(report['all_weighted_joints_verified']
                                                                           for report in reports.values())}
    return result | {'exact_prior_neck_omission_report_sha256': SLEEVE_PRIOR_SHA} if neck else result


def self_test():
    # Explicit waist, translated spine slots and a fully explicit distal joint.
    # Swapping the two missing-translation companions can satisfy their local linear checks,
    # so it must fail against the original explicit distal translation.
    scale, rotation, translation = TRIPLETS
    order = [('waist', None), ('spine_01', 'waist'), ('spine_02', 'spine_01'), ('end', 'spine_02')]
    fields = {name: {scale: (1., 1., 1.), rotation: (0., 0., 0.)} for name, _ in order}
    fields['waist'][translation], fields['end'][translation] = (0., 1., 0.), (0., 4., 0.)

    def inverse_y(y):
        return ((1., 0., 0., 0.), (0., 1., 0., -y), (0., 0., 1., 0.), IDENTITY[3])

    inverses = dict(zip((name for name, _ in order), map(inverse_y, (1, 3, 6, 10)), strict=True))
    args = {'convention': (AXES[0], False), 'required': set(inverses), 'omissions': SPINES}
    poses, derived, fail = compose_chain(order, fields, inverses, **args)
    assert not fail and derived == list(SPINES) and poses['end'][1][3] == 10.
    swapped = inverses | {'spine_01': inverses['spine_02'], 'spine_02': inverses['spine_01']}
    assert compose_chain(order, fields, swapped, **args)[2] == {'end': 'explicit_local_chain_and_companion_model_identity_mismatch'}
    fields['spine_01'][scale] = (2., 1., 1.)
    assert compose_chain(order, fields, inverses, **args)[2]['spine_01'] == 'explicit_scale_rotation_companion_relative_linear_mismatch'
    fields['spine_01'][scale] = (1., 1., 1.)
    order[-1] = ('neck', 'spine_02')
    order.append(('head', 'neck'))
    fields['neck'] = {scale: (1., 1., 1.), rotation: (0., 0., 0.)}
    fields['head'] = fields.pop('end')
    inverses['neck'], inverses['head'] = inverse_y(7), inverse_y(11)
    neck_args = args | {'required': {'waist', 'spine_01', 'spine_02', 'neck', 'head'}, 'omissions': (*SPINES, 'neck')}
    assert compose_chain(order, fields, inverses, **neck_args)[1:] == ([*SPINES, 'neck'], {})
    wrong = inverses | {'neck': inverses['head'], 'head': inverses['neck']}
    assert compose_chain(order, fields, wrong, **neck_args)[2] == {'head': 'explicit_local_chain_and_companion_model_identity_mismatch'}
    print('Absolute waist identity, omitted translation reconstruction, same-chain swap and independent linear mismatch passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--probe', action='store_true', help='Inspect the two exact original skeleton members in the private slot')
    parser.add_argument('--neck', action='store_true', help='Include the independently checked omitted Violet neck translation')
    options = parser.parse_args()
    if options.probe:
        print(json.dumps(probe(neck=options.neck), allow_nan=False), flush=True)
    else:
        self_test()
