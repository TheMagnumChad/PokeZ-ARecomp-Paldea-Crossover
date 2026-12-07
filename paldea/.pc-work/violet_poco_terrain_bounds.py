"""Corroborate terrain root grid lanes against exact typed heightfield items."""

from hashlib import sha256
import json
from math import isfinite
import re
import struct
from time import monotonic

from violet_poco_terrain_collision import KEY, PATH
from violet_poco_terrain_grid import ROOT_LIMIT, TILES, grid_matches, root_lanes, root_path
from violet_poco_terrain_root import DELTA, DELTA_SHA, IMAGE, PRIVATE, bounded, exact_source, flatten, require
from violet_scene_collision_convert import data_range
from violet_scene_collision_tags import MAX_COLLISION, inspect_tagged
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_house_geometry_probe import decode_items, following
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp


GRID_SHA = '4fc16ec1514fb14883c94c14d03fe9573152608a689f5d3362ddc9af154dd062'
COLLISION_SHA = '561c1fd7b31affc67b5c5ba2c93de164f733b92bcefeb173794ea5c77be84a78'
HEIGHTFIELD = 'hknpHeightFieldBoundingVolume'
LEVEL = 'hknpMinMaxQuadTree::MinMaxLevel'
STEP = 500.0
ROW_FIELDS = (((10, 0), 'inline', 0, 'f32'), ((10, 1), 'inline', 0, 'f32'))
ITEM_LIMIT = 512
MATCH_LIMIT = 12


def sealed_report(label, expected):
    raw, _ = bounded(PRIVATE / 'runs' / label / 'child.log', 64 * 1024)
    require(sha256(raw).hexdigest() == expected, 'poco_bounds_private_prior_report_changed')
    return json.loads(raw)


def box_candidates(data):
    # Test adjacent aligned vec4 pairs within the named item's own span only.
    result = {}
    for start in range(0, len(data) - 31, 16):
        low = struct.unpack_from('<3f', data, start)
        high = struct.unpack_from('<3f', data, start + 16)
        if not all(isfinite(v) and (v == 0 or 1e-8 <= abs(v) <= 1e6) for v in (*low, *high)):
            continue
        axes = tuple(zip(low, high))
        if (all(a <= b for a, b in axes)
                and all(axes[i][1] - axes[i][0] == STEP for i in (0, 2))):
            result[start] = axes
    return result


def compare_boxes(samples, root_bounds):
    offsets = set(samples[0]).intersection(*samples[1:])
    corroborated = []
    local = []
    for at in sorted(offsets):
        by_tile = [sample[at] for sample in samples]
        for row_axis, col_axis in ((0, 2), (2, 0)):
            if [box[row_axis] for box in by_tile] != root_bounds:
                continue
            column = [box[col_axis] for box in by_tile]
            step = column[1][0] - column[0][0]
            if abs(step) == STEP and column == [
                    tuple(value + step * tile[1] for value in column[0]) for tile in TILES]:
                corroborated.append({'item_relative_aabb_offset_candidate': at, 'row_box_axis': row_axis,
                                     'column_box_axis': col_axis, 'bounds_xyz_by_tile': by_tile})
        if all(tuple(box[axis] for axis in (0, 2)) == tuple(by_tile[0][axis] for axis in (0, 2))
               for box in by_tile):
            local.append(at)
    return {'coordinate_candidates_by_tile': corroborated[:MATCH_LIMIT], 'coordinate_candidate_count': len(corroborated),
            'shared_xz_box_pair_offsets_with_invariant_horizontal_bounds': local[:MATCH_LIMIT],
            'shared_xz_box_pair_offset_count': len(offsets), 'reflected_field_semantics_or_absolute_world_frame_verified': False}


def inspect_collider(payload):
    tags = inspect_tagged(payload)
    report = {'sdk_tokens': tags['sdk_tokens'], 'tag_tree_validated': tags['tag_tree_validated']}
    if not tags['tag_tree_validated'] or tags['sdk_tokens'] != ['20210100']:
        return dict(report, status='legacy_heightfield_tag_not_verified'), {}
    try:
        items, _ = decode_items(payload)
    except ValueError:
        return dict(report, status='strict_legacy_item_decode_refused'), {}
    shapes = [item for item in items if item['type_name'] == HEIGHTFIELD and item['count'] == 1]
    if len(shapes) != 1:
        return dict(report, status='exact_named_heightfield_item_absent'), {}
    shape, = shapes
    begin, end = data_range(payload)
    start = shape['data_offset']
    stop = following(shape, items, end - begin)
    size = stop - start
    by_type = {name: [item['count'] for item in items if item['type_name'] == name]
               for name in (LEVEL, 'hkUint32')}
    report.update(item_data_offset=start, inferred_item_span_bytes=size, exact_named_tree_items=by_type)
    if not 32 <= size <= ITEM_LIMIT:
        return dict(report, status='named_heightfield_span_outside_bound'), {}
    return dict(report, status='named_heightfield_prefix_checked'), box_candidates(payload[begin + start:begin + stop])


def main():
    receipt, _, _ = exact_source()
    delta = sealed_report('paldea-violet-poco-path-owner-delta-01', DELTA_SHA)
    observed = {row['owner']: row for row in delta['physical_followup_candidates']}
    grid = sealed_report('paldea-violet-poco-terrain-grid-01', GRID_SHA)
    original = sealed_report('paldea-violet-poco-terrain-collision-01', COLLISION_SHA)
    baseline = original['one_exact_decoded_member']
    require(original['logical_path'] == PATH and baseline['member_hash'] == f'{KEY:016x}'
            and original['wire_and_geometry']['typed_entry_counts'][HEIGHTFIELD] == 1,
            'poco_bounds_prior_heightfield_witness_changed')
    roots = grid['exact_admitted_terrain_roots']
    paths = [root_path(*tile) for tile in TILES]
    cols = [path.removesuffix('.trtrr') + '.trcol' for path in paths]
    require([(tuple(row['tile_indices']), row['canonical_path']) for row in roots] == list(zip(TILES, paths)),
            'poco_bounds_prior_root_family_changed')
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(IMAGE.resolve(strict=True) == IMAGE and sha256(index).hexdigest() == receipt['bound_sha256']['source_romfs_index'],
            'poco_bounds_native_romfs_index_changed')
    stamp = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 18
    catalog = archive_members(IMAGE, stamp[0], {fnv(path) for path in paths + cols}, budget)
    lanes, boxes, heightfields = [], [], []
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        for root, root_pathname, collision in zip(roots, paths, cols, strict=True):
            owner = flatten(root_pathname)
            seen = observed[owner]
            span = (seen['archive_interval_start'], seen['retained']['indexed_interval_bytes'])
            key = fnv(root_pathname)
            require(owner == root['pack'] and catalog[key] == [owner] and seen['both_runs_complete_indexed_interval'] is True
                    and 0 < span[1] <= 32 * 1024 and archive.packs.get(fnv(owner)) == span,
                    'poco_bounds_exact_repeated_owner_changed')
            archive.read_pack(owner, maximum_width=span[1])
            entry, payload, refusal = read_member(archive, owner, key, ROOT_LIMIT)
            require(not refusal and all(root[field] == value for field, value in entry.items()),
                    'poco_bounds_verified_root_digest_changed')
            lanes.append(root_lanes(payload, budget, depth=3))
            colkey = fnv(collision)
            metadata = {'logical_path': collision, 'same_owner_catalogue_matches': len(catalog[colkey])}
            candidates = {}
            if catalog[colkey] == [owner]:
                col, content, refusal = read_member(archive, owner, colkey, MAX_COLLISION)
                metadata.update(entry=col, refusal=refusal)
                if not refusal:
                    require(collision != PATH or col == baseline, 'poco_bounds_baseline_collision_bytes_changed')
                    geometry, candidates = inspect_collider(content)
                    metadata.update(geometry=geometry)
            boxes.append(candidates)
            heightfields.append(metadata)
        require(archive.total_read == grid['original_pack_bytes_read'], 'poco_bounds_pack_read_budget_changed')
    require(source_stamp(IMAGE) == stamp, 'poco_bounds_original_romfs_changed')
    row_bounds = [tuple(values[key] for key in ROW_FIELDS) for values in lanes]
    require(row_bounds == [(row * STEP, (row + 1) * STEP) for row, _ in TILES], 'poco_bounds_known_root_rows_changed')
    print(json.dumps({'root_grid_sha256': GRID_SHA, 'first_heightfield_receipt_sha256': COLLISION_SHA,
                      'first_index_bounds_by_tile': row_bounds, 'depth_three_root_grid': grid_matches(lanes),
                      'same_stem_heightfields': heightfields, 'typed_item_box_comparison': compare_boxes(boxes, row_bounds),
                      'specific_poco_path_player_tile_verified': False}, allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'poco_bounds_probe_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
