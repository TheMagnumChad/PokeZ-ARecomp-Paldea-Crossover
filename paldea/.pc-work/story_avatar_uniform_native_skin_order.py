"""Complete exact named Z-A joint destinations for both traced p2 uniform rows."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from time import monotonic

from story_avatar_binding_probe import read_descriptor
from story_avatar_rest_probe import SKELETONS
from story_avatar_shared_trace import RUNS
from story_avatar_uniform_skin_order import (
    FOOTWEAR_CONTROL, PALETTE_RUN, PALETTE_SHA, REST_SHA, ROWS, active_rows, explicit_order, skeleton_baselines,
)
from story_avatar_uniform_trace import bounded, pinned
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_stage import source_stamp
from za_native_station_asset_identity import archive_reads
from za_native_trace_packs import INPUT, PRIVATE, trace_rows


VIOLET_ORDER_RUN = 'paldea-story-avatar-violet-uniform-skin-order-01'
VIOLET_ORDER_SHA = '6edef33bc6b4e0551bd536e230d3fa9a357c789941d762e1ee7529dcb731a5c0'
FOOTWEAR_STAGE_SHA = 'a8aa428f72934bef5da3ffa014afb242a89b4e4990f2609ef65ac1bc4fc22d52'
FOOTWEAR_TRACE_SHA = 'e8b0d34f63d6952b71bd49ca89d6d5c4840a398b09c80d2addadd01b6b01b19b'
FOOTWEAR_RUN_SHA = '75b2aed4075cc586b6cdd1122f19f44df5904b96083b81bb5cd991cf3fb0b788'
FOOTWEAR_RUN = 'za-ftw-pilot-03'
COMPANION_COUNT = 76


def footwear_receipt():
    qa = PRIVATE / 'unified-za-qa'
    stage = pinned(qa / '_ingredients/violet-ftw0004-pilot-01/receipt.json', FOOTWEAR_STAGE_SHA)
    run = pinned(qa / FOOTWEAR_RUN / 'receipt.json', FOOTWEAR_RUN_SHA)
    raw, _ = bounded(qa / FOOTWEAR_RUN / 'romfs-reads.log', 256 * 1024)
    if (sha256(raw).hexdigest() != FOOTWEAR_TRACE_SHA or run['exit_code'] != 0
            or run['game_render_series_complete'] is not True or run['seeded_qa_save'] is not True
            or run['global_input_or_desktop_switch'] is not False):
        raise ValueError('Expected the exact successful private footwear pilot trace')
    lod0 = stage['lod_remaps']['lod0']
    by_path = {row['logical_path']: row for row in stage['files']}
    alias = stage['single_native_path_shadowed']
    outputs = {role: next(row for row in stage['files'] if row['sha256'] == digest)
               for role, digest in lod0['output_sha256'].items()}
    keys = {alias, *(row['logical_path'] for row in outputs.values())}
    if (set(outputs) != {'mesh', 'buffer'} or len(keys) != 3
            or {int(raw): value for raw, value in lod0['joint_ids_by_violet_id'].items()} != FOOTWEAR_CONTROL
            or lod0['slot10_companion_words_preserved'] is not True):
        raise ValueError('Expected the exact live-pilot footwear numeric map and patched resources')
    full = {}
    for number, (label, offset, width, _) in enumerate(trace_rows(BytesIO(raw)), 1):
        path = label.decode('ascii', 'backslashreplace')
        if path in keys and offset == 0 and width == by_path[path]['size']:
            full.setdefault(path, number)
    if set(full) != keys:
        raise ValueError('Expected complete runtime reads of the footwear model and both patched LOD0 assets')
    return {'run': FOOTWEAR_RUN, 'stage_receipt_sha256': FOOTWEAR_STAGE_SHA, 'runtime_read_ordinals': full}


def destination_rows(source, observed, target_by_name):
    result, maps = {}, {}
    for label in ROWS:
        source_rows = source[label]
        frequency, _ = observed[label]
        if (len(source_rows) != len(frequency)
                or {row['raw_id']: row['weighted_lanes'] for row in source_rows} != frequency):
            raise ValueError('Source explicit index map differs from the measured active rows')
        changes = []
        for row in source_rows:
            raw = row['raw_id']
            name = row['joint_name_by_explicit_violet_slot5']
            destination = target_by_name.get(name)
            if (row['za_slot5_if_already_observed'] is not None
                    and destination != row['za_slot5_if_already_observed']):
                raise ValueError('New destination ID disagrees with the earlier exact named field')
            if maps.setdefault(raw, (name, destination)) != (name, destination):
                raise ValueError('The uniform rows assign different names or destinations to a shared joint ID')
            changes.append({'violet_raw_id': raw, 'joint_name': name, 'weighted_lanes': row['weighted_lanes'],
                            'za_raw_id': destination})
        result[label] = {'joints': changes, 'names_missing_from_explicit_za_ids': [
            row['joint_name'] for row in changes if row['za_raw_id'] is None],
            'all_active_lanes_have_exact_destination': all(row['za_raw_id'] is not None for row in changes)}
    return result, len(maps)


def main():
    violet = pinned(PRIVATE / 'runs' / VIOLET_ORDER_RUN / 'child.log', VIOLET_ORDER_SHA)
    palette = pinned(PRIVATE / 'runs' / PALETTE_RUN / 'child.log', PALETTE_SHA)
    rest = pinned(INPUT / 'story-avatar-rest-proof-01.json', REST_SHA)['titles']
    names = skeleton_baselines()
    if (violet['kind'] != 'violet_uniform_explicit_body_joint_index_probe' or violet['source_unchanged'] is not True
            or violet['p2_palette_receipt_sha256'] != PALETTE_SHA or violet['rest_receipt_sha256'] != REST_SHA
            or violet['joint_row_index_field'] != [1, 5] or violet['explicit_joint_ids'] != 72
            or {int(raw): value for raw, value in violet['prior_footwear_id_pairs_reproduced'].items()} != FOOTWEAR_CONTROL
            or not all(violet['skeleton']['native_encoded_member_coverage'].values())):
        raise ValueError('Expected the exact accepted Violet uniform explicit order')
    observed = active_rows(palette)
    control = footwear_receipt()
    image = INPUT / 'za/romfs.bin'
    path, pack, size, digest = SKELETONS['za']
    expected = rest['za']
    key = fnv(path)
    if (expected['logical_path'] != path or expected['other_root_table_counts'] != {'2': COMPANION_COUNT, '3': 54}
            or (expected['archive_member']['pack'], expected['archive_member']['member_hash'],
                expected['archive_member']['decoded_size_declared'], expected['archive_member']['decoded_sha256'])
            != (pack, f'{key:016x}', size, digest)):
        raise ValueError('Expected the prior exact native Z-A skeleton and companion arrays')
    before, budget = source_stamp(image), _Budget()
    budget.deadline = monotonic() + 14
    if archive_members(image, before[0], {key}, budget) != {key: [pack]}:
        raise ValueError('Expected the unique native Z-A p0 skeleton owner')
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        reads = {run: archive_reads(run, archive.end - archive.start) for run in RUNS}
        native, payload = read_descriptor(archive, path, pack, reads)
        if (native != {field: expected[field] for field in native}
                or not all(native['native_encoded_member_coverage'].values())
                or sha256(payload).hexdigest() != digest or set(archive.opened) != {pack}):
            raise ValueError('Native Z-A skeleton digest or runtime encoded coverage changed')
        order = explicit_order(payload, names['za'], budget, companion_count=COMPANION_COUNT)
    if source_stamp(image) != before:
        raise ValueError('Z-A source changed during wardrobe joint inspection')
    target = {name: raw for raw, name in order.items()}
    for name, row in expected['focus_record_envelopes'].items():
        if (raw := row['in_range_untyped_scalar_words'].get('5')) is not None and target.get(name) != raw:
            raise ValueError('Destination joint IDs disagree with retained rest witnesses')
    source = {raw: name for name, row in rest['violet']['focus_record_envelopes'].items()
              if (raw := row['in_range_untyped_scalar_words'].get('5')) is not None}
    footwear = {raw: target.get(source[raw]) for raw in FOOTWEAR_CONTROL}
    if footwear != FOOTWEAR_CONTROL:
        raise ValueError('Destination joint names do not reproduce the live footwear numeric map')
    rows, distinct = destination_rows(violet['active_joints'], observed, target)
    report = {'kind': 'violet_uniform_exact_native_joint_destinations', 'violet_order_receipt_sha256': VIOLET_ORDER_SHA,
              'native_skeleton': native, 'native_named_joint_ids': len(order), 'joint_row_index_field': [1, 5],
              'distinct_active_uniform_ids': distinct, 'rows': rows,
              'live_footwear_numeric_control': dict(control, map_reproduced=footwear),
              'all_active_uniform_ids_mapped': all(row['all_active_lanes_have_exact_destination'] for row in rows.values()),
              'bind_pose_and_live_uniform_fit_verified': False, 'clothing_resolver_semantics_verified': False,
              'source_unchanged': True}
    print(json.dumps(report, separators=(',', ':'), allow_nan=False), flush=True)


def self_test():
    source = {label: [{'raw_id': 4, 'joint_name_by_explicit_violet_slot5': 'waist', 'weighted_lanes': 9,
                       'za_slot5_if_already_observed': 1},
                      {'raw_id': 7, 'joint_name_by_explicit_violet_slot5': 'other', 'weighted_lanes': 2,
                       'za_slot5_if_already_observed': None}] for label in ROWS}
    counted = {label: ({4: 9, 7: 2}, {}) for label in ROWS}
    rows, count = destination_rows(source, counted, {'waist': 1})
    assert count == 2 and all(row['names_missing_from_explicit_za_ids'] == ['other'] for row in rows.values())
    rows, _ = destination_rows(source, counted, {'waist': 1, 'other': 0})
    assert all(row['all_active_lanes_have_exact_destination'] for row in rows.values())
    try:
        destination_rows(source, counted, {'waist': 2, 'other': 0})
    except ValueError as error:
        assert str(error) == 'New destination ID disagrees with the earlier exact named field'
    else:
        raise AssertionError('An inconsistent prior destination ID must be refused')
    print('Uniform native destination synthetic checks passed')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        main()
