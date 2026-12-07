"""Test the original Violet right upper-arm/elbow companion pair in one pinned skeleton."""

from argparse import ArgumentParser
import json
from math import isfinite
from time import monotonic

from story_avatar_binding_probe import child_rows
from story_avatar_first_lod_stage import PROOFS
from story_avatar_native_lwb_body_probe import DESTINATION_RUN, DESTINATION_SHA
from story_avatar_pose_candidates import local_matrix, multiply, ordered_parents
from story_avatar_rest_probe import audit, float_blocks
from story_avatar_uniform_arm_chain import SLEEVE_RUN, SLEEVE_SHA, TRIPLETS
from story_avatar_uniform_right_arm_bind import JOINTS, RESIDUAL_LIMIT, inline_columns
from story_avatar_uniform_skin_order import ROWS, explicit_order
from story_avatar_uniform_sleeve_binding import BINDING_SHA
from story_avatar_uniform_sleeve_geometry import ARM_RUN, ARM_SHA
from story_avatar_uniform_trace import pinned
from violet_scene_dependencies import _Budget, _Reader
from za_native_trace_packs import INPUT, PRIVATE


STOCK_RUN = 'paldea-story-avatar-uniform-right-arm-bind-01'
STOCK_SHA = '8cdace1a84035bd24d2714cf058993404854b1d017f2152c55f6d44ae7bd2164'
COMPANION_COUNT = 72
UPPER, ELBOW = JOINTS


def nonsingular_affine(matrix):
    a, b, c = (row[:3] for row in matrix[:3])
    determinant = (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                   + a[2] * (b[0] * c[1] - b[1] * c[0]))
    return isfinite(determinant) and abs(determinant) > 1e-8


def check_relative(elbow_fields, upper_inverse, elbow_inverse):
    if set(elbow_fields) != set(TRIPLETS) or elbow_fields[TRIPLETS[1]] != (0., 0., 0.):
        return {'status': 'explicit_zero_elbow_rotation_unverified', 'relative_bind_hypothesis_passed': False}
    if not all(nonsingular_affine(matrix) for matrix in (upper_inverse, elbow_inverse)):
        return {'status': 'degenerate_candidate_bind_matrix', 'relative_bind_hypothesis_passed': False}
    # Since upper is the direct parent, L_elbow * inverse(G_elbow) = inverse(G_upper).
    # Explicit zero rotation makes axis order and angle units immaterial in this local equation.
    local = local_matrix(tuple(elbow_fields[route] for route in TRIPLETS), (0, 1, 2), (0, 1, 2), False)

    def residual(child_inverse, parent_inverse):
        composed = multiply(local, child_inverse)
        return max(abs(got - want) for row, expected in zip(composed, parent_inverse, strict=True)
                   for got, want in zip(row, expected, strict=True))

    own = residual(elbow_inverse, upper_inverse)
    swapped = residual(upper_inverse, elbow_inverse)
    supported = own <= RESIDUAL_LIMIT < swapped
    return {'status': 'same_title_relative_parent_elbow_identity' if supported else 'relative_parent_elbow_identity_unverified',
            'relative_bind_hypothesis_passed': supported, 'explicit_zero_elbow_rotation': True,
            'own_max_residual': own, 'swapped_max_residual': swapped}


def inspect_violet(payload, names, budget, witnessed, expected_chain):
    root = _Reader(memoryview(payload), budget).root
    rows, companions = (child_rows(root, slot) for slot in (1, 2))
    ids = explicit_order(payload, names, budget, companion_count=COMPANION_COUNT)
    if ({name: raw for raw, name in ids.items() if name in JOINTS} != JOINTS
            or expected_chain.get(ELBOW) != UPPER):
        raise ValueError('Expected exact Violet right sleeve IDs and direct parent')
    ranked = ordered_parents(expected_chain)
    selected = set(JOINTS)
    for name, parent in reversed(ranked):
        if name in selected and parent is not None:
            selected.add(parent)
    missing, elbow_fields = {}, {}
    for name, parent in ranked:
        if name not in selected:
            continue
        row = rows[names.index(name)]
        if row.scalar(4, 'i', -1) != (names.index(parent) if parent is not None else -1):
            raise ValueError('Expected exact retained Violet right arm ancestry')
        fields = {route: values for route, values in float_blocks(row) if route in TRIPLETS and len(values) == 3}
        if name in JOINTS:
            prior = witnessed[name]
            if (prior['explicit_skin_id'] != JOINTS[name] or prior['observed_parent_name'] != parent
                    or fields != {route: tuple(values) for route, values in prior['triplets_by_route'].items()}):
                raise ValueError('Exact donor right sleeve joint witness changed')
        if name == ELBOW:
            elbow_fields = fields
        if absent := sorted(set(TRIPLETS) - fields.keys()):
            missing[name] = absent
    available = {name: inline_columns(companions[raw]) for name, raw in JOINTS.items()}
    result = {'named_right_chain_joint_count': len(selected), 'missing_explicit_chain_triplets': missing,
              'four_column_roles_present': {name: matrix is not None for name, matrix in available.items()}}
    if any(matrix is None for matrix in available.values()):
        return dict(result, status='exact_inline_column_layout_not_reproduced', relative_bind_hypothesis_passed=False)
    return dict(result, **check_relative(elbow_fields, available[UPPER], available[ELBOW]))


def main():
    stock = pinned(PRIVATE / 'runs' / STOCK_RUN / 'child.log', STOCK_SHA)
    sleeve = pinned(PRIVATE / 'runs' / SLEEVE_RUN / 'child.log', SLEEVE_SHA)
    chain = pinned(PRIVATE / 'runs' / ARM_RUN / 'child.log', ARM_SHA)
    wardrobe = pinned(PRIVATE / 'runs' / DESTINATION_RUN / 'child.log', DESTINATION_SHA)
    skeleton = pinned(INPUT / PROOFS[1], BINDING_SHA)['titles']['violet']['skeleton']
    donor = sleeve['skeletons']['violet']
    active = [joint for joint in wardrobe['rows'][ROWS[1]]['joints'] if joint['joint_name'] in JOINTS]
    if (stock['layout_hypothesis_passed'] is not True or stock['right_sleeve_joint_ids'] != JOINTS
            or stock['sleeve_receipt_sha256'] != SLEEVE_SHA or stock['prior_right_arm_chain_sha256'] != ARM_SHA
            or chain['prior_sleeve_receipt_sha256'] != SLEEVE_SHA or sleeve['kind'] != 'exact_sleeve_palette_and_rest_witness'
            or len(active) != len(JOINTS) or {row['joint_name']: row['violet_raw_id'] for row in active} != JOINTS
            or any(not 0 < row['weighted_lanes'] or row['za_raw_id'] != JOINTS[row['joint_name']] for row in active)
            or any(donor[k] != skeleton[k] for k in ('archive_member', 'logical_path', 'native_encoded_member_coverage'))
            or skeleton['native_encoded_member_coverage'] is not None):
        raise ValueError('Expected the pinned stock format control and exact archive-only Violet sleeve joint bindings')
    budget = _Budget()
    budget.deadline = monotonic() + 15
    result = audit(INPUT / 'violet/extracted/v400/romfs/romfs.bin', 'violet', skeleton, budget,
                   describe=lambda data, names, b: inspect_violet(data, names, b, donor['arm_records'],
                                                                  chain['titles']['violet']['parent_chain']))
    print(json.dumps(dict(result, kind='violet_p0_right_sleeve_relative_bind_hypothesis',
                          stock_format_control_sha256=STOCK_SHA, wardrobe_joint_receipt_sha256=DESTINATION_SHA,
                          donor_archive_only=True, right_sleeve_joint_ids=JOINTS, skeleton_members_decoded=1,
                          absolute_donor_bind_pose_verified=False, donor_rotation_convention_verified=False,
                          native_sleeve_fit_verified=False, positions_written=0), allow_nan=False), flush=True)


def self_test():
    fields = dict(zip(TRIPLETS, ((1., 1., 1.), (0., 0., 0.), (.25, 0., 0.)), strict=True))
    upper = ((1., 0., 0., -1.), (0., 1., 0., -2.), (0., 0., 1., -3.), (0., 0., 0., 1.))
    elbow = ((1., 0., 0., -1.25), *upper[1:])
    result = check_relative(fields, upper, elbow)
    assert result['relative_bind_hypothesis_passed'] and result['own_max_residual'] == 0.
    assert result['swapped_max_residual'] == .5
    assert not check_relative(fields, elbow, upper)['relative_bind_hypothesis_passed']
    singular = ((0., 0., 0., 0.), *upper[1:])
    assert check_relative(fields, singular, elbow)['status'] == 'degenerate_candidate_bind_matrix'
    fields[TRIPLETS[1]] = (0., 0., .01)
    assert check_relative(fields, upper, elbow)['status'] == 'explicit_zero_elbow_rotation_unverified'
    print('Synthetic Violet relative bind identity, swapped negative, singular and nonzero-rotation checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    self_test() if parser.parse_args().self_test else main()
