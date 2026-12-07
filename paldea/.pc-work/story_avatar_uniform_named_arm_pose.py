"""Check one exact, independently named Violet skeleton table for affine witnesses."""

import json
import sys
from time import monotonic

from story_avatar_binding_probe import child_rows, direct_name
from story_avatar_first_lod_stage import PROOFS
from story_avatar_native_lwb_body_probe import DESTINATION_RUN, DESTINATION_SHA
from story_avatar_pose_candidates import ordered_parents
from story_avatar_rest_probe import audit, float_blocks, inline_spans
from story_avatar_uniform_arm_chain import SLEEVE_RUN, SLEEVE_SHA
from story_avatar_uniform_skin_order import ROWS
from story_avatar_uniform_sleeve_binding import BINDING_SHA
from story_avatar_uniform_trace import pinned
from violet_scene_dependencies import _Budget, _Reader
from za_native_trace_packs import INPUT, PRIVATE


ARMS = tuple(f'{side}_{joint}' for side in ('left', 'right')
             for joint in ('arm_01_roll', 'arm_02_sub', 'arm_02_roll', 'hand_roll'))
CONTROLS = ('left_leg_02_sub', 'right_leg_02_sub')
NAMED_ROWS = ARMS + CONTROLS


def affine_shapes(values):
    """Shape hypotheses only. Matrix order and meaning need an independent identity."""
    if len(values) == 12:
        return ('3_rows_of_4', '4_rows_of_3')
    if len(values) != 16:
        return ()
    return tuple(layout for layout, edge in (('homogeneous_final_row', values[12:]),
                                              ('homogeneous_final_column', values[3::4]))
                 if all(abs(x - y) <= 1e-4 for x, y in zip(edge, (0., 0., 0., 1.), strict=True)))


def describe(payload, names, budget, active):
    root = _Reader(memoryview(payload), budget).root
    joints, alternate = (child_rows(root, slot) for slot in (1, 3))
    if ([direct_name(row, 0) for row in joints] != names
            or tuple(direct_name(row, 0) for row in alternate) != NAMED_ROWS):
        raise ValueError('Exact main and independently named alternate Violet p0 rows changed')
    parents = {}
    for name, row in zip(names, joints, strict=True):
        ordinal = row.scalar(4, 'i', -1)
        if not -1 <= ordinal < len(names):
            raise ValueError('Named p0 parent outside the verified hierarchy')
        parents[name] = names[ordinal] if ordinal != -1 else None
    ordered_parents(parents)
    records = {}
    for name, row in zip(NAMED_ROWS, alternate, strict=True):
        ordinal = names.index(name)
        raw_id = joints[ordinal].scalar(5, 'i', -1)
        if name in active and raw_id != active[name]['violet_raw_id']:
            raise ValueError('Independent alternate name failed its exact active primary joint ID check')
        blocks = {route: {'candidate_layouts': layouts, 'values': values}
                  for route, values in float_blocks(row) if (layouts := affine_shapes(values))}
        records[name] = {'primary_joint_ordinal': ordinal, 'primary_parent': parents[name], 'primary_skin_id': raw_id,
                         'alternate_field_spans': {i: size for i, (_, size) in inline_spans(row).items()},
                         'affine_shaped_blocks': blocks}
    shared = set.intersection(*(set(records[name]['affine_shaped_blocks']) for name in ARMS))
    return {'named_alternate_rows': records, 'shared_arm_affine_shaped_routes': sorted(shared),
            'outside_named_rows_inspected_for_affines': 0,
            'status': 'named_shapes_require_independent_identity' if shared else 'no_common_named_arm_affine_shape'}


def admission():
    binding = pinned(INPUT / PROOFS[1], BINDING_SHA)
    skeleton = binding['titles']['violet']['skeleton']
    witness, = [row for row in skeleton['ordered_name_vector_witnesses']
                if (row['root_vector_slot'], row['element_name_slot']) == (3, 0)]
    if tuple(witness['ordered_names']) != NAMED_ROWS:
        raise ValueError('Expected the exact ten previously identified named alternate rows')
    prior = pinned(PRIVATE / 'runs' / SLEEVE_RUN / 'child.log', SLEEVE_SHA)
    destination = pinned(PRIVATE / 'runs' / DESTINATION_RUN / 'child.log', DESTINATION_SHA)['rows'][ROWS[1]]
    active = {row['joint_name']: row for row in destination['joints'] if row['joint_name'] in ARMS}
    common = set(prior['stock_cloth_identity_palette']['cloth_active_ids']) & set(prior['mapped_donor_cloth_palette']['cloth_active_ids'])
    if (prior['kind'] != 'exact_sleeve_palette_and_rest_witness' or set(active) != set(ARMS)
            or {row['za_raw_id'] for row in active.values()} - common):
        raise ValueError('Expected every named arm roll and sub joint to carry active weight on both cloth controls')
    return skeleton, active


def main():
    skeleton, active = admission()
    budget = _Budget()
    budget.deadline = monotonic() + 15
    image = INPUT / 'violet/extracted/v400/romfs/romfs.bin'
    result = audit(image, 'violet', skeleton, budget, describe=lambda body, names, b: describe(body, names, b, active))
    print(json.dumps({'kind': 'violet_exact_named_alternate_arm_affine_shape', 'binding_receipt_sha256': BINDING_SHA,
                      'sleeve_receipt_sha256': SLEEVE_SHA, 'violet_archive_only': True, 'report': result,
                      'inverse_bind_or_matrix_layout_verified': False, 'positions_written': 0},
                     separators=(',', ':'), allow_nan=False), flush=True)


def self_test():
    _, active = admission()
    row_affine = (1., 0., 0., .1, 0., 1., 0., .2, 0., 0., 1., .3, 0., 0., 0., 1.)
    assert len(active) == len(ARMS) and len({row['violet_raw_id'] for row in active.values()}) == len(ARMS)
    assert affine_shapes(row_affine) == ('homogeneous_final_row',)
    assert affine_shapes(row_affine[:12]) == ('3_rows_of_4', '4_rows_of_3')
    assert affine_shapes((.1,) * 16) == ()
    assert affine_shapes((1., 0., 0.)) == ()
    print('Named arm witness affine-shape self-check passed.')


if __name__ == '__main__':
    self_test() if sys.argv[1:] == ['--self-test'] else main()
