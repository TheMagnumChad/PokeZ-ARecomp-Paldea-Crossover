"""Falsify one inverse-bind layout on the two active right sleeve joints of stock Z-A p0."""

from argparse import ArgumentParser
from itertools import permutations
import json
from math import isfinite
import struct
from time import monotonic

from story_avatar_binding_probe import child_rows
from story_avatar_first_lod_stage import PROOFS
from story_avatar_pose_candidates import IDENTITY, local_matrix, multiply, ordered_parents
from story_avatar_rest_probe import audit, float_blocks, inline_spans
from story_avatar_uniform_arm_chain import SLEEVE_RUN, SLEEVE_SHA, TRIPLETS
from story_avatar_uniform_skin_order import explicit_order
from story_avatar_uniform_sleeve_binding import BINDING_SHA
from story_avatar_uniform_sleeve_geometry import ARM_RUN, ARM_SHA
from story_avatar_uniform_trace import pinned
from violet_scene_dependencies import _Budget, _Reader
from za_native_trace_packs import INPUT, PRIVATE


JOINTS = {'right_arm_01': 36, 'right_arm_02': 37}
COMPANION_COUNT = 76
RESIDUAL_LIMIT = .0001
XYZ = struct.Struct('<3f')


def inline_columns(companion):
    spans = inline_spans(companion)
    if {slot: width for slot, (_, width) in spans.items()} != {0: 1, 1: 1, 2: 4}:
        return None
    try:
        at = companion.pointer(2, required=True)
        if at < companion.at + companion.byte_size:
            return None
        candidate = companion.reader.table(at)
        columns = inline_spans(candidate)
        if len(columns) != 4 or any(columns.get(slot, (0, 0))[1] != XYZ.size for slot in range(4)):
            return None
        values = [XYZ.unpack_from(candidate.reader.data, columns[slot][0]) for slot in range(4)]
    except ValueError:
        companion.reader.budget.check()
        return None
    if any(not isfinite(value) for column in values for value in column):
        return None
    return tuple(zip(*values)) + (IDENTITY[3],)


def identity_residual(world, inverse):
    product = multiply(world, inverse)
    return max(abs(got - expected) for row, baseline in zip(product, IDENTITY, strict=True)
               for got, expected in zip(row, baseline, strict=True))


def score(order, triplets, inverses):
    first, second = JOINTS
    results = []
    for axes in permutations(range(3)):
        for degrees in (False, True):
            world = {None: IDENTITY}
            for name, parent in order:
                world[name] = multiply(world[parent], local_matrix(triplets[name], (0, 1, 2), axes, degrees))
            own = max(identity_residual(world[name], inverse) for name, inverse in inverses.items())
            swapped = max(identity_residual(world[first], inverses[second]), identity_residual(world[second], inverses[first]))
            if not (isfinite(own) and isfinite(swapped)):
                raise ValueError('Nonfinite right arm identity residual')
            results.append({'matrix_axis_product': ''.join('XYZ'[axis] for axis in axes),
                            'angle_unit': 'degrees' if degrees else 'radians', 'own_residual': own, 'swapped_residual': swapped})
    matching = [item for item in results if item['own_residual'] <= RESIDUAL_LIMIT]
    swapped_min = min(item['swapped_residual'] for item in results)
    verified = len(matching) == 1 and swapped_min > RESIDUAL_LIMIT
    return {'layout_hypothesis_passed': verified, 'conventions_tested': len(results), 'matching_conventions': matching,
            'best_own_residual': min(item['own_residual'] for item in results), 'best_swapped_residual': swapped_min,
            'status': 'one_same_title_right_arm_identity' if verified else 'right_arm_identity_unverified'}


def inspect_za(payload, names, budget, prior, expected_chain):
    root = _Reader(memoryview(payload), budget).root
    rows, companions = (child_rows(root, slot) for slot in (1, 2))
    ids = explicit_order(payload, names, budget, companion_count=COMPANION_COUNT)
    if {name: raw for raw, name in ids.items() if name in JOINTS} != JOINTS:
        raise ValueError('Explicit right sleeve palette IDs changed')
    # Select the two active joints and their existing ancestor chain only.
    ranked = ordered_parents(expected_chain)
    selected = set(JOINTS)
    for name, parent in reversed(ranked):
        if name in selected and parent is not None:
            selected.add(parent)
    order = [(name, parent) for name, parent in ranked if name in selected]
    triplets = {}
    for name, parent in order:
        row = rows[names.index(name)]
        parent_id = row.scalar(4, 'i', -1)
        if parent_id != (names.index(parent) if parent is not None else -1):
            raise ValueError('Exact prior right arm parent chain changed')
        fields = {route: values for route, values in float_blocks(row) if route in TRIPLETS and len(values) == 3}
        prior_fields = prior[name]['triplets_by_route'] if name in prior else None
        if prior_fields is not None and fields != {route: tuple(values) for route, values in prior_fields.items()}:
            raise ValueError('Exact right sleeve joint triplets changed')
        if set(fields) != set(TRIPLETS):
            return {'status': 'missing_explicit_ancestor_triplet', 'joint': name, 'layout_hypothesis_passed': False}
        triplets[name] = tuple(fields[route] for route in TRIPLETS)
    inverses = {name: inline_columns(companions[raw]) for name, raw in JOINTS.items()}
    if any(matrix is None for matrix in inverses.values()):
        return {'status': 'exact_inline_column_layout_not_reproduced', 'layout_hypothesis_passed': False,
                'four_column_roles_present': {name: matrix is not None for name, matrix in inverses.items()}}
    return score(order, triplets, inverses)


def main():
    prior = pinned(PRIVATE / 'runs' / SLEEVE_RUN / 'child.log', SLEEVE_SHA)
    chain = pinned(PRIVATE / 'runs' / ARM_RUN / 'child.log', ARM_SHA)
    skeleton = pinned(INPUT / PROOFS[1], BINDING_SHA)['titles']['za']['skeleton']
    stock = prior['skeletons']['za']
    controls = (prior['stock_cloth_identity_palette'], prior['mapped_donor_cloth_palette'])
    if (prior['kind'] != 'exact_sleeve_palette_and_rest_witness'
            or chain['prior_sleeve_receipt_sha256'] != SLEEVE_SHA
            or any(stock[k] != skeleton[k] for k in ('archive_member', 'logical_path', 'native_encoded_member_coverage'))
            or any(not set(JOINTS.values()) <= set(row['cloth_active_ids']) for row in controls)):
        raise ValueError('Exact native p0 skeleton and shared right sleeve coverage changed')
    budget = _Budget()
    budget.deadline = monotonic() + 15
    result = audit(INPUT / 'za/romfs.bin', 'za', skeleton, budget, describe=lambda data, names, b: inspect_za(
        data, names, b, stock['arm_records'], chain['titles']['za']['parent_chain']))
    print(json.dumps(dict(result, kind='native_p0_one_right_sleeve_bind_hypothesis', sleeve_receipt_sha256=SLEEVE_SHA,
                          prior_right_arm_chain_sha256=ARM_SHA, right_sleeve_joint_ids=JOINTS, skeleton_members_decoded=1,
                          violet_inverse_bind_or_sleeve_fit_verified=False, positions_written=0), allow_nan=False), flush=True)


def self_test():
    from math import pi
    import sys
    from probe_world_resources import REFERENCE

    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_trinity_resource_metadata import Builder

    def exact_companion(columns):
        builder = Builder()
        root = builder.table({0: ('B', 0), 1: ('B', 0), 2: ('p', 0)}, 3)
        vtable = root - struct.unpack_from('<i', builder.data, root)[0]
        struct.pack_into('<HH', builder.data, vtable + 4, 6, 7)
        table = builder.table({i: ('12s', XYZ.pack(*col)) for i, col in enumerate(columns)}, 4)
        builder.ref(root, 2, table)
        body = builder.finish(root)
        return _Reader(memoryview(body), _Budget()).root

    first, second = JOINTS
    order = [('chara_root', None), (first, 'chara_root'), (second, first)]
    triplets = {name: ((1., 1., 1.), (0., 0., 0.), position) for name, position in (
        ('chara_root', (0., 0., 0.)), (first, (1., 2., 3.)), (second, (0., 2., 0.)))}
    basis = ((1., 0., 0.), (0., 1., 0.), (0., 0., 1.))
    inverses = {first: inline_columns(exact_companion((*basis, (-1., -2., -3.)))),
                second: inline_columns(exact_companion((*basis, (-1., -4., -3.))))}
    result = score(order, triplets, inverses)
    assert result['best_own_residual'] == 0 and result['best_swapped_residual'] == 2
    assert not result['layout_hypothesis_passed'] and len(result['matching_conventions']) == 12
    assert inline_columns(exact_companion(basis)) is None
    triplets[first] = ((1., 1., 1.), (pi / 2, pi / 2, 0.), (1., 2., 3.))
    triplets[second] = ((1., 1., 1.), (0., pi / 2, pi / 2), (0., 2., 0.))
    inverses[first] = inline_columns(exact_companion(((0., 1., 0.), (0., 0., -1.), (-1., 0., 0.), (3., -1., 2.))))
    inverses[second] = inline_columns(exact_companion(((0., 0., 1.), (1., 0., 0.), (0., 1., 0.), (-2., -3., -3.))))
    result = score(order, triplets, inverses)
    assert result['layout_hypothesis_passed'] and result['matching_conventions'][0]['matrix_axis_product'] == 'ZYX'
    print('Synthetic mixed-axis positive, swapped-role, missing-column and ambiguous-convention checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    self_test() if parser.parse_args().self_test else main()
