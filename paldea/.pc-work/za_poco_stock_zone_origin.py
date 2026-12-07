"""Test whether the known Poco volume origin is outside the exact stock collision envelope."""

from argparse import ArgumentParser
from hashlib import sha256
import json

from build_za_hotel_host_clock import PRIVATE, require
from story_avatar_uniform_trace import pinned
from verify_violet_academy_walk_runtime import read_json
from za_native_hotel_saved_pose_compare import released_report
from za_poco_independent_scene import OUTDOOR_WILD_ZONE_REBASE_RUN, QA
import za_poco_stock_zone_collision_shape as stock
from za_poco_private_volume_rebase import NAMESPACE_JOB, NAMESPACE_SHA
from za_poco_wild_zone_qa import VOLUME_JOB, VOLUME_SHA


REBASE_SHA = '47fb744cf166909978feb537bedd83997e5bcb2291588359caa5e466de8bbed3'
SHAPE_JOB = 'paldea-za-poco-stock-zone-collision-shape-01'
SHAPE_SHA = '1d13e51ec83619df6d8cdc548a1afc716a894190d3c29533d615762fadfd4f3a'
BODY_SHA = 'a91e8c1868e613b3d21b60d5fc272af2e52673fd211b3fa59140c56b94362d38'
BODY_BYTES = 11404


def origin_relation(boxes):
    low = tuple(min(box[0][i] for box in boxes) for i in range(3))
    high = tuple(max(box[1][i] for box in boxes) for i in range(3))
    axes = [i for i in range(3) if low[i] > 0 or high[i] < 0]
    return {'outside_union_bounds': bool(axes), 'excluding_xyz_axes': ['xyz'[axis] for axis in axes],
            'inside_or_on_one_section_box': any(all(a <= 0 <= b for a, b in zip(lo, hi)) for lo, hi in boxes)}


def admission():
    prior = released_report(SHAPE_JOB, SHAPE_SHA)
    namespace = released_report(NAMESPACE_JOB, NAMESPACE_SHA)
    volume = released_report(VOLUME_JOB, VOLUME_SHA)
    label = OUTDOOR_WILD_ZONE_REBASE_RUN
    run = pinned(QA / label / 'receipt.json', REBASE_SHA)
    profile = read_json(PRIVATE / 'runs' / f'paldea-unified-za-{label}' / 'profile.json')
    proof = run['poco_wild_zone']
    reads = run['poco_terrain_scene']['zone_dependency']['stock_collider_complete_archive_reads']
    require(prior['member']['decoded_sha256'] == BODY_SHA and prior['member']['decoded_size_declared'] == BODY_BYTES
            and prior['shape'] == {'typed_shape_inventory': {'hknpMeshShape': 1}, 'validated_item_records': 27,
                                   'validated_patch_groups': 0, 'status': 'mesh_coordinates_or_boundary_not_fully_proved'}
            and volume['private_root_origin_is_exact_supported_poco_save_pose'] is True
            and volume['same_original_collision_component'] is True
            and namespace['attachment_flags']['keep_world_srt'] is False and namespace['attachment_flags']['attach_transform'] is False
            and namespace['object_layers'] == [] and namespace['tags'] == []
            and (profile['status'], profile['exit_code'], profile['lease_released'], profile['all_children_exited']) == ('passed', 0, True, True)
            and proof['passed'] is True and proof['unchanged_native_arrival_checkpoint_verified'] is True
            and proof['private_volume_template_path_repair']['all_other_scene_bytes_verified'] is True
            and reads and any(row['member_bytes_in_read'] == stock.EXTENT[1] for row in reads),
            'The exact native rebase, origin identity and original bounded collision witness changed')


def inspect(payload, budget, *, observe_geometry=None):
    require((len(payload), sha256(payload).hexdigest()) == (BODY_BYTES, BODY_SHA), 'The exact admitted stock shape member changed')
    tags = stock.inspect_tagged(payload)
    require(tags['tag_tree_validated'] and tags['sdk_tokens'] == ['20220200'], 'The checked native layout differs')
    _, fields = stock.inspect_type(payload)
    names, _ = stock.decode_staged(payload, fields, count_includes_null=True, split_high_prefix=True, allow_unambiguous_zero=True)
    index = stock.indexes(payload, names)
    require(index['item_records'] == 27 and index['patch_groups'] == 0, 'The exact stock ITEM-only contract changed')
    rows = index['resolved_item_records']
    try:
        data, items, sections, simd = stock.item_layout(payload, rows)
    except (AssertionError, KeyError, StopIteration, ValueError, stock.struct.error):
        return {'status': 'exact_stock_section_links_or_array_layout_unavailable', 'local_origin_coverage': None}
    bounds = []
    meshes = []
    errors = []
    primitives = 0
    expected = sum(row['count'] for row in rows if row['type_name'] == 'hknpMeshShape::GeometrySection::Primitive')
    require(0 < expected <= 512, 'The exact stock geometry primitive count exceeded its bound')
    for ordinal in range(sections['count']):
        budget.check()
        at = sections['data_offset'] + ordinal * 48
        try:
            packing, boxes, _ = stock.section_packing(data, at, items, simd)
            if len(boxes) != 1:
                errors.append({'section': ordinal, 'reason': 'no_unique_corroborated_independent_box', 'candidate_boxes': len(boxes)})
                continue
            proof, mesh = stock.bounds_from_packing(data, at, packing)
            if (proof['low'], proof['high']) != boxes[0]:
                errors.append({'section': ordinal, 'reason': 'mesh_geometry_does_not_reproduce_independent_box'})
                continue
        except (AssertionError, KeyError, IndexError, StopIteration, ValueError, stock.struct.error):
            errors.append({'section': ordinal, 'reason': 'stock_layout_cannot_reconstruct_full_section_box'})
            continue
        bounds.append(boxes[0])
        meshes.append(mesh)
        primitives += len(mesh[1])
    complete = len(bounds) == sections['count'] == sum(row['count'] for row in rows if row['type_name'] == stock.SECTION) and primitives == expected
    if complete and observe_geometry is not None:
        observe_geometry(meshes, bounds)
    return {'status': 'complete_original_local_bounds' if complete else 'incomplete_independently_corroborated_boxes',
            'declared_sections': sections['count'], 'corroborated_sections': len(bounds), 'section_diagnostics': errors,
            'all_original_primitives_covered': complete, 'local_origin_coverage': origin_relation(bounds) if complete else None}


def probe():
    admission()
    report = stock.probe(geometry_analysis=inspect)
    return {'kind': 'za_poco_original_volume_origin_geometry_diagnostic', 'rebased_native_receipt_sha256': REBASE_SHA,
            'exact_source_shape_sha256': SHAPE_SHA, 'asset_local_zero_is_placed_root_origin': True,
            'closed_volume_required_for_exclusion': False, 'actual_native_position_or_zone_occupancy_verified': False,
            'one_exact_original_owner_bytes_read': report['owner_payload_bytes_read'], 'result': report['shape'], 'positions_or_payload_written': False}


def self_test():
    assert origin_relation([((1, -1, -1), (2, 1, 1)), ((3, -2, -2), (4, 2, 2))])['excluding_xyz_axes'] == ['x']
    gap = origin_relation([((-2, -1, -1), (-1, 1, 1)), ((1, -1, -1), (2, 1, 1))])
    assert gap == {'outside_union_bounds': False, 'excluding_xyz_axes': [], 'inside_or_on_one_section_box': False}
    print('Conservative outside-union proof and disjoint-section negative passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
