"""Corroborate one uniform's active IDs against explicit Violet p0 joint records."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from time import monotonic

from story_avatar_binding_probe import child_rows, direct_name, read_descriptor
from story_avatar_rest_probe import SKELETONS, inline_spans
from story_avatar_uniform_skin_probe import MESH, skeleton_baselines
from story_avatar_uniform_trace import IMAGE, RUNS, bounded, pinned, retained_trace
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv
from violet_scene_stage import source_stamp
from za_native_trace_packs import INPUT, PACK_ARCHIVE, PRIVATE


PALETTE_RUN = 'paldea-story-avatar-violet-uniform-skin-probe-02'
PALETTE_SHA = '24f427c47ea29597420c6fa32f81cad8ccc3b27e5e98f2174beb3d2f839a3243'
REST_SHA = '71ac46bf3591cd49f30a9d0b1c4eb6bc003b8a3b01b55a2fcd61163f0de26576'
ROWS = ('drs02_bottoms_mesh_shape', 'drs02_tops_mesh_shape')
TOP_MIRRORS = ((10, 36), (11, 37), (12, 38), (30, 56), (31, 57), (32, 58), (33, 59))
FOOTWEAR_CONTROL = {63: 64, 64: 65, 65: 66, 68: 70, 69: 71, 70: 72}


def explicit_order(payload, expected_names, budget, *, companion_count):
    root = _Reader(memoryview(payload), budget).root
    rows = child_rows(root, 1)
    if ([direct_name(row, 0) for row in rows] != expected_names
            or len(child_rows(root, 2)) != companion_count):
        raise ValueError('Expected the exact named joint and companion arrays')
    index, absent = {}, []
    for name, row in zip(expected_names, rows):
        at = inline_spans(row).get(5)
        if at is None:
            absent.append(name)
            continue
        if at[1] != 4:
            raise ValueError('Expected each explicit joint-ID candidate to be one scalar word')
        raw = row.scalar(5, 'i')
        if raw in index:
            raise ValueError('Duplicate explicit joint-ID candidate')
        index[raw] = name
    if absent != ['chara_root', 'origin'] or set(index) != set(range(companion_count)):
        raise ValueError('Explicit named joint IDs do not cover the companion table exactly')
    return index


def active_rows(palette):
    rows = palette['diagnostic']['mesh_rows']
    if (palette['kind'] != 'violet_uniform_p2_two_row_skin_palette_probe' or palette['mesh']['logical_path'] != MESH
            or palette['source_unchanged'] is not True or palette['diagnostic']['structurally_supported_row_pairings'] != [[0, 1]]
            or [row['mesh_name'] for row in rows] != list(ROWS)):
        raise ValueError('Expected the exact p2 two-row palette receipt')
    result = {}
    for row in rows:
        if row['status'] != 'indexed_skin_lane_diagnostic' or not row['all_indexed_vertices_match_u16_unit_sum']:
            raise ValueError('Uniform active values lack independently measured weights')
        frequency = {int(raw): count for raw, count in row['active_u8_histogram_under_u16_weights'].items()}
        slots = {item['observed_u32_slot0']: item['observed_u32_slot1'] for item in row['slot10_rows']}
        if (row['active_index_scheme_candidates'] != {'direct_slot10_values': True, 'slot10_local_row_ordinals': False}
                or set(frequency) != set(slots) or len(slots) != len(row['slot10_rows'])):
            raise ValueError('Expected exact direct uniform IDs and per-ID companion words')
        result[row['mesh_name']] = frequency, slots
    return result


def compare(index, rows, retained, target_names):
    focus = retained['violet']['focus_record_envelopes']
    known = {raw: name for name, row in focus.items() if (raw := row['in_range_untyped_scalar_words'].get('5')) is not None}
    if any(index.get(raw) != name for raw, name in known.items()):
        raise ValueError('Explicit joint ID fields differ from prior independent rest witnesses')
    lower, _ = rows[ROWS[0]]
    top, companions = rows[ROWS[1]]
    if (lower.get(60) != 424 or lower.get(62) != 192 or lower.get(67) != 192
            or [index.get(raw) for raw in (60, 62, 67)] != ['hips', 'left_leg_01', 'right_leg_01']):
        raise ValueError('Explicit joint IDs failed the independent dominant-bottom and mirror witnesses')
    matches = []
    for left, right in TOP_MIRRORS:
        name, peer = index[left], index[right]
        if (top[left] != top[right] or companions[left] != companions[right]
                or not name.startswith('left_') or peer != 'right_' + name.removeprefix('left_')):
            raise ValueError('Explicit joint IDs failed a paired sleeve evidence check')
        matches.append({'raw_pair': [left, right], 'exact_joint_names': [name, peer],
                        'weighted_lane_count_each': top[left]})
    za = retained['za']['focus_record_envelopes']
    preserved = {raw: za[index[raw]]['in_range_untyped_scalar_words']['5'] for raw in FOOTWEAR_CONTROL}
    if preserved != FOOTWEAR_CONTROL:
        raise ValueError('Explicit joint name alignment changes the proven footwear numeric control')
    return {
        'dominant_bottom_joint_and_side_pair': {raw: index[raw] for raw in (60, 62, 67)},
        'matching_sleeve_pairs': matches, 'prior_footwear_id_pairs_reproduced': preserved,
        'active_joints': {label: [
            {'raw_id': raw, 'joint_name_by_explicit_violet_slot5': index[raw], 'weighted_lanes': count,
             'same_name_present_on_za_p0': index[raw] in target_names,
             'za_slot5_if_already_observed': za.get(index[raw], {}).get('in_range_untyped_scalar_words', {}).get('5')}
            for raw, count in sorted(frequency.items())] for label, (frequency, _) in rows.items()},
    }


def main():
    palette = pinned(PRIVATE / 'runs' / PALETTE_RUN / 'child.log', PALETTE_SHA)
    rows = active_rows(palette)
    rest = pinned(INPUT / 'story-avatar-rest-proof-01.json', REST_SHA)['titles']
    names = skeleton_baselines()
    path, pack, size, digest = SKELETONS['violet']
    expected = rest['violet']['archive_member']
    if ((rest['violet']['logical_path'], expected['pack'], expected['decoded_size_declared'], expected['decoded_sha256'])
            != (path, pack, size, digest) or rest['violet']['other_root_table_counts'] != {'2': 72, '3': 10}):
        raise ValueError('Expected one exact previous p0 skeleton and root-table shape')
    source_traces = {label: retained_trace(label, proof) for label, proof in RUNS.items()}
    raw, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    if {trace[2] for trace in source_traces.values()} != {sha256(raw).hexdigest()}:
        raise ValueError('Expected the shared Violet source index')
    stamp, key = source_stamp(IMAGE), fnv(path)
    budget = _Budget()
    budget.deadline = monotonic() + 14
    if archive_members(IMAGE, stamp[0], {key}, budget) != {key: [pack]}:
        raise ValueError('Violet body skeleton unique archive owner changed')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        traces = {}
        for label, (observed, _, _) in source_traces.items():
            if any(subject != PACK_ARCHIVE.encode() or not width or at + width > archive.end - archive.start
                   for subject, at, width, _ in observed):
                raise ValueError('Violet retained trace archive ranges changed')
            traces[label] = [(ordinal, at, at + width, ms) for ordinal, (_, at, width, ms) in enumerate(observed, 1)]
        member, payload = read_descriptor(archive, path, pack, traces)
        if member['archive_member'] != expected or sha256(payload).hexdigest() != digest or set(archive.opened) != {pack}:
            raise ValueError('Violet body skeleton exact archive readback changed')
        index = explicit_order(payload, names['violet'], budget, companion_count=72)
        evidence = compare(index, rows, rest, names['za'])
    if source_stamp(IMAGE) != stamp:
        raise ValueError('Violet source changed during uniform skin order check')
    report = {'kind': 'violet_uniform_explicit_body_joint_index_probe', 'p2_palette_receipt_sha256': PALETTE_SHA,
              'rest_receipt_sha256': REST_SHA, 'skeleton': member, 'joint_row_index_field': [1, 5],
              'explicit_joint_ids': len(index), 'root_slot2_companion_rows': 72, **evidence,
              'exact_garment_runtime_binding_verified': False, 'clothing_resolver_semantics_verified': False,
              'visible_uva_model_equipped_verified': False, 'source_unchanged': True}
    body = json.dumps(report, separators=(',', ':'), allow_nan=False)
    if len(body.encode('utf-8')) > 32 * 1024:
        raise ValueError('Explicit uniform joint metadata output bound')
    print(body, flush=True)


def self_test():
    import sys
    from probe_world_resources import REFERENCE

    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_trinity_resource_metadata import Builder

    def fixture(raw_ids):
        b = Builder()
        root = b.table({1: ('p', 0), 2: ('p', 0)}, 3)
        vector = b.vector(4)
        b.ref(root, 1, vector)
        for ordinal, (name, raw) in enumerate(zip(names, (None, None, *raw_ids))):
            fields = {0: ('p', 0)}
            if raw is not None:
                fields[5] = ('I', raw)
            row = b.table(fields, 6)
            b.entry(vector, ordinal, row)
            b.ref(row, 0, b.raw_string(name.encode('ascii')))
        other = b.vector(2)
        b.ref(root, 2, other)
        for ordinal in range(2):
            b.entry(other, ordinal, b.table({0: ('I', ordinal)}, 1))
        return b.finish(root)

    names = ['chara_root', 'origin', 'hips', 'waist']
    assert explicit_order(fixture([1, 0]), names, _Budget(), companion_count=2) == {0: 'waist', 1: 'hips'}
    try:
        explicit_order(fixture([1, 1]), names, _Budget(), companion_count=2)
    except ValueError as error:
        assert str(error) == 'Duplicate explicit joint-ID candidate'
    else:
        raise AssertionError('A nonunique scalar order must be refused')
    print('Uniform explicit joint ID synthetic checks passed')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        main()
