"""Check absolute and direct relative bind math for five active uniform shorts joints."""

from argparse import ArgumentParser
from itertools import permutations
import json
from time import monotonic

from story_avatar_binding_probe import child_rows
from story_avatar_first_lod_stage import PROOFS
from story_avatar_native_lwb_body_probe import DESTINATION_RUN, DESTINATION_SHA
from story_avatar_pose_candidates import IDENTITY, local_matrix, multiply, ordered_parents
from story_avatar_rest_probe import audit, float_blocks
from story_avatar_uniform_arm_chain import TRIPLETS
from story_avatar_uniform_right_arm_bind import RESIDUAL_LIMIT, identity_residual, inline_columns
from story_avatar_uniform_skin_order import REST_SHA, ROWS, explicit_order
from story_avatar_uniform_skin_probe import BINDING_SHA
from story_avatar_uniform_trace import pinned
from story_avatar_uniform_violet_right_arm_bind import nonsingular_affine
from violet_scene_dependencies import _Budget, _Reader
from za_native_trace_packs import INPUT, PRIVATE


# Source and destination raw field-5 IDs are independently sealed in the uniform map.
JOINTS = {'hips': (60, 62), 'left_leg_01': (62, 63), 'right_leg_01': (67, 69),
          'spine_01': (2, 1), 'spine_02': (3, 2)}
HIP_AND_THIGHS = ('hips', 'left_leg_01', 'right_leg_01')
WRONG_BIND = {'hips': 'left_leg_01', 'left_leg_01': 'right_leg_01', 'right_leg_01': 'left_leg_01',
              'spine_01': 'spine_02', 'spine_02': 'spine_01'}


def matrix_distance(first, second):
    return max(abs(a - b) for row_a, row_b in zip(first, second, strict=True)
               for a, b in zip(row_a, row_b, strict=True))


def absolute_group(samples, names):
    available = [sample for sample in samples if all(name in sample['absolute'] for name in names)]
    own = [sample for sample in available if all(sample['absolute'][name][0] <= RESIDUAL_LIMIT for name in names)]
    swaps = [residual for sample in own for name in names if (residual := sample['absolute'][name][1]) is not None]
    swapped = min(swaps, default=None)
    same_worlds = bool(own) and all(matrix_distance(sample['world'][name], own[0]['world'][name]) <= RESIDUAL_LIMIT
                                    for sample in own for name in names)
    return {'joints': list(names), 'chain_and_inverse_available': bool(available),
            'own_matching_conventions': [sample['convention'] for sample in own],
            'best_max_own_residual': min((max(sample['absolute'][name][0] for name in names)
                                          for sample in available), default=None),
            'minimum_wrong_companion_residual_on_own_matches': swapped,
            'all_own_matches_agree_in_model_space': same_worlds,
            'absolute_identity_and_swapped_negative_passed': same_worlds and len(swaps) == len(own) * len(names)
            and swapped is not None and swapped > RESIDUAL_LIMIT}


def evaluate(order, fields, inverses, *, selected=None):
    parents = dict(order)
    samples = []
    for axes in permutations(range(3)):
        for degrees in (False, True):
            local = {name: local_matrix(tuple(values[route] for route in TRIPLETS), (0, 1, 2), axes, degrees)
                     for name, values in fields.items() if set(values) == set(TRIPLETS)}
            world = {None: IDENTITY}
            for name, parent in order:
                if name in local and parent in world:
                    world[name] = multiply(world[parent], local[name])
            sample = {'convention': {'matrix_axis_product': ''.join('XYZ'[axis] for axis in axes),
                                     'angle_unit': 'degrees' if degrees else 'radians'},
                      'world': world, 'absolute': {}, 'relative': {}}
            for name in JOINTS:
                if name not in inverses:
                    continue
                wrong = WRONG_BIND[name]
                if name in world:
                    sample['absolute'][name] = (identity_residual(world[name], inverses[name]),
                                                identity_residual(world[name], inverses[wrong]) if wrong in inverses else None)
                if name in local and (parent := parents[name]) in inverses:
                    # A direct relative match can hold with the same unknown model-space correction on both inverse binds.
                    own = matrix_distance(multiply(local[name], inverses[name]), inverses[parent])
                    swapped = matrix_distance(multiply(local[name], inverses[parent]), inverses[name])
                    sample['relative'][name] = (own, swapped)
            samples.append(sample)
    relative = {}
    for name in JOINTS:
        observed = [sample for sample in samples if name in sample['relative']]
        own = [sample for sample in observed if sample['relative'][name][0] <= RESIDUAL_LIMIT]
        relative[name] = {'direct_parent': parents[name], 'local_and_both_inverses_available': bool(observed),
                          'best_own_residual': min((sample['relative'][name][0] for sample in observed), default=None),
                          'minimum_parent_child_swap_residual_on_own_matches': min(
                              (sample['relative'][name][1] for sample in own), default=None),
                          'own_and_swapped_negative_conventions': [sample['convention'] for sample in own
                                                                  if sample['relative'][name][1] > RESIDUAL_LIMIT]}
    hips = absolute_group(samples, HIP_AND_THIGHS)
    if selected is not None:
        if not hips['absolute_identity_and_swapped_negative_passed']:
            raise ValueError('Cannot select a lower-body affine without both absolute and swapped controls')
        matching = [sample['world'] for sample in samples if sample['convention'] in hips['own_matching_conventions']]
        for name in HIP_AND_THIGHS:
            if max(matrix_distance(world[name], matching[0][name]) for world in matching) > 1e-6:
                raise ValueError('Matching conventions give ambiguous model-space affine values')
            selected[name] = (matching[0][name], inverses[name])
    return {'absolute_hips_and_thighs': hips,
            'absolute_all_five_active_joints': absolute_group(samples, JOINTS),
            'absolute_individual_joints': {name: absolute_group(samples, (name,)) for name in JOINTS},
            'direct_relative_links': relative, 'conventions_tested': len(samples)}


def inspect(payload, names, budget, *, id_column, previous, selected=None):
    cap = (72, 76)[id_column]
    ids = explicit_order(payload, names, budget, companion_count=cap)
    by_name = {name: raw for raw, name in ids.items()}
    if {name: by_name.get(name) for name in JOINTS} != {name: pair[id_column] for name, pair in JOINTS.items()}:
        raise ValueError('The five explicit lower-body joint IDs changed')
    root = _Reader(memoryview(payload), budget).root
    rows, companions = (child_rows(root, slot) for slot in (1, 2))
    parents = {}
    for name, row in zip(names, rows, strict=True):
        raw = row.scalar(4, 'i', -1)
        if not -1 <= raw < len(names):
            raise ValueError('Parent left the exact named p0 joint hierarchy')
        parents[name] = None if raw == -1 else names[raw]
    prior, = previous['parent_field_candidates']
    if any(parents[name] != parent for name, parent in prior['focus_direct_parent_names'].items()):
        raise ValueError('Lower hierarchy no longer agrees with the sealed rest evidence')
    ordered = ordered_parents(parents)
    required = set(JOINTS)
    for name, parent in reversed(ordered):
        if name in required and parent is not None:
            required.add(parent)
    order = [(name, parent) for name, parent in ordered if name in required]
    by_row = dict(zip(names, rows, strict=True))
    fields = {name: {route: values for route, values in float_blocks(by_row[name])
                     if route in TRIPLETS and len(values) == 3} for name, _ in order}
    missing = {name: sorted(set(TRIPLETS) - values.keys()) for name, values in fields.items()
               if set(values) != set(TRIPLETS)}
    inverse_names = sorted(set(JOINTS) | {parents[name] for name in JOINTS if parents[name] is not None})
    inverses, roles = {}, {}
    for name in inverse_names:
        raw = by_name.get(name)
        candidate = inline_columns(companions[raw]) if raw is not None else None
        if candidate is not None and nonsingular_affine(candidate):
            inverses[name] = candidate
        roles[name] = {'explicit_joint_id': raw, 'nonsingular_four_column_shape': name in inverses}
    return {'required_named_ancestor_chain': dict(order), 'missing_explicit_triplets': missing,
            'observed_companion_shapes': roles, **evaluate(order, fields, inverses, selected=selected)}


def checked_binds(budget, *, selected=None):
    rest = pinned(INPUT / 'story-avatar-rest-proof-01.json', REST_SHA)['titles']
    binding = pinned(INPUT / PROOFS[1], BINDING_SHA)['titles']
    destination = pinned(PRIVATE / 'runs' / DESTINATION_RUN / 'child.log', DESTINATION_SHA)
    mapped = destination['rows'][ROWS[0]]
    pairs = {row['joint_name']: (row['violet_raw_id'], row['za_raw_id']) for row in mapped['joints']}
    weights = {row['joint_name']: row['weighted_lanes'] for row in mapped['joints']}
    if (destination['kind'] != 'violet_uniform_exact_native_joint_destinations' or len(mapped['joints']) != 5
            or mapped['all_active_lanes_have_exact_destination'] is not True or mapped['names_missing_from_explicit_za_ids']
            or pairs != JOINTS or any(weight <= 0 for weight in weights.values())
            or tuple(weights[name] for name in HIP_AND_THIGHS) != (424, 192, 192)):
        raise ValueError('Expected the exact five active shorts slots and their retained weighted lane counts')
    reports = {}
    for index, (title, path) in enumerate((('violet', 'violet/extracted/v400/romfs/romfs.bin'), ('za', 'za/romfs.bin'))):
        skeleton = binding[title]['skeleton']
        keys = ('logical_path', 'archive_member', 'native_encoded_member_coverage')
        if (any(skeleton[key] != rest[title][key] for key in keys)
                or title == 'za' and any(skeleton[key] != destination['native_skeleton'][key] for key in keys)):
            raise ValueError('The prior rest or mapped native skeleton input changed')
        reports[title] = audit(INPUT / path, title, skeleton, budget,
                               describe=lambda body, names, b: inspect(body, names, b, id_column=index, previous=rest[title],
                                                                       selected=selected[title] if selected is not None else None))
    return {'kind': 'uniform_shorts_five_exact_named_companion_bind_checks', 'titles': reports,
            'shorts_joint_destinations_sha256': DESTINATION_SHA, 'rest_receipt_sha256': REST_SHA,
            'weighted_lanes_by_joint': weights, 'identity_residual_limit': RESIDUAL_LIMIT,
            'violet_archive_only': True, 'skeleton_members_decoded': 2,
            'posed_skin_visibility_or_live_fit_verified': False, 'positions_written': 0}


def main():
    budget = _Budget()
    budget.deadline = monotonic() + 17
    print(json.dumps(checked_binds(budget), allow_nan=False, separators=(',', ':')), flush=True)


def self_test():
    def translation(x, y):
        return ((1., 0., 0., x), (0., 1., 0., y), IDENTITY[2], IDENTITY[3])

    offsets = {'chara_root': (0., 0.), 'hips': (0., 2.), 'left_leg_01': (-1., -1.),
               'right_leg_01': (1., -1.), 'spine_01': (0., 1.), 'spine_02': (0., .5)}
    order = [('chara_root', None), ('hips', 'chara_root'), ('left_leg_01', 'hips'), ('right_leg_01', 'hips'),
             ('spine_01', 'hips'), ('spine_02', 'spine_01')]
    fields = {name: dict(zip(TRIPLETS, ((1., 1., 1.), (0., 0., 0.), (*offset, 0.)), strict=True))
              for name, offset in offsets.items()}
    matrices = {'hips': translation(0., -2.), 'left_leg_01': translation(1., -1.), 'right_leg_01': translation(-1., -1.),
                'spine_01': translation(0., -3.), 'spine_02': translation(0., -3.5)}
    valid = evaluate(order, fields, matrices)
    assert valid['absolute_all_five_active_joints']['absolute_identity_and_swapped_negative_passed']
    assert len(valid['absolute_all_five_active_joints']['own_matching_conventions']) == 12
    selected = {}
    assert evaluate(order, fields, matrices, selected=selected) == valid and set(selected) == set(HIP_AND_THIGHS)
    swapped = matrices | {'left_leg_01': matrices['right_leg_01'], 'right_leg_01': matrices['left_leg_01']}
    assert not evaluate(order, fields, swapped)['absolute_hips_and_thighs']['absolute_identity_and_swapped_negative_passed']
    try:
        evaluate(order, fields, swapped, selected={})
    except ValueError:
        pass
    else:
        raise AssertionError('Swapped affine companions must never be selected')
    fields['chara_root'] = {}
    relative_only = evaluate(order, fields, matrices)
    assert not relative_only['absolute_hips_and_thighs']['chain_and_inverse_available']
    assert relative_only['direct_relative_links']['left_leg_01']['own_and_swapped_negative_conventions']
    print('Synthetic absolute agreement, swapped thighs, and relative-only missing-root checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    self_test() if parser.parse_args().self_test else main()
