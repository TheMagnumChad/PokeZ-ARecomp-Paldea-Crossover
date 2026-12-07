"""Compare five already observed terrain roots for an independent atlas grid witness."""

from hashlib import sha256
import json
from math import isfinite
import re
import struct
from time import monotonic

from violet_poco_terrain_root import DELTA, DELTA_SHA, IMAGE, PRIVATE, bounded, exact_source, flatten, require
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_hotel_pose import pointer_view, storage_widths


TILES = ((0, 0), (0, 1), (1, 0), (0, 2), (0, 3))
ROOT_SHA = 'd858ff783681b68e00e0d6899a569a6bcf74d5613d1806d13ada772313f5b924'
ROOT_RECEIPT_SHA = 'c3249257d399cc10203858489ac0288a09116cc85fd619a9cf468eb7fcdbe6ff'
ROOT_LIMIT = 16 * 1024
LANE_LIMIT = 96
MATCH_LIMIT = 16


def root_path(row, column):
    suffix = f'{row:02}_{column:02}'
    return f'field_graphic/terrain/terrain_{suffix}/ter_{suffix}.trtrr'


def root_lanes(payload, budget, *, depth=1):
    root = _Reader(memoryview(payload), budget).root
    lanes = {}
    table_count = 0

    def visit(table, route, remaining):
        nonlocal table_count
        table_count += 1
        require(len(table.slots) <= 32 and table_count <= 20, 'poco_grid_table_or_slot_limit')
        for slot, width in sorted(storage_widths(table).items()):
            field = route + (slot,)
            at = table.at + table.slots[slot]
            kind, target = pointer_view(table, slot, width)
            if kind == 'table' and remaining:
                visit(target, field, remaining - 1)
            elif kind == 'candidate_float_vector' and target is not None:
                for lane, value in enumerate(target['values']):
                    lanes[field, 'vector', lane, 'f32'] = value
            elif kind is None and width in (4, 8, 12, 16):
                for lane in range(width // 4):
                    cell = at + 4 * lane
                    integer, = struct.unpack_from('<i', payload, cell)
                    value, = struct.unpack_from('<f', payload, cell)
                    if abs(integer) <= 1_000_000:
                        lanes[field, 'inline', lane, 'i32'] = integer
                    if isfinite(value) and (value == 0 or 1e-8 <= abs(value) <= 1e7):
                        lanes[field, 'inline', lane, 'f32'] = value
    visit(root, (), depth)
    require(len(lanes) <= LANE_LIMIT, 'poco_grid_numeric_lane_limit')
    return lanes


def grid_matches(samples):
    common = set(samples[0]).intersection(*samples[1:])
    axes = {'row': [], 'column': []}
    for lane in sorted(common):
        values = [sample[lane] for sample in samples]
        origin, col_neighbor, row_neighbor = values[:3]
        dr, dc = row_neighbor - origin, col_neighbor - origin
        predictions = [origin + row * dr + col * dc for row, col in TILES]
        tolerance = 0 if lane[-1] == 'i32' else max(map(abs, values + predictions)) * 2 ** -21
        if any(abs(actual - expected) > tolerance for actual, expected in zip(values, predictions, strict=True)):
            continue
        if abs(dr) > 8 * tolerance and abs(dc) <= tolerance:
            axis, stride = 'row', dr
        elif abs(dc) > 8 * tolerance and abs(dr) <= tolerance:
            axis, stride = 'column', dc
        else:
            continue
        axes[axis].append({'field_lane': lane, 'origin': origin, 'index_stride': stride,
                           'held_out_max_absolute_error': max(abs(a - b) for a, b in zip(values[3:], predictions[3:]))})
    return {'shared_numeric_lanes': len(common), 'matches_by_index_axis': {
                axis: {'count': len(rows), 'bounded_witnesses': rows[:MATCH_LIMIT]} for axis, rows in axes.items()},
            'holdouts_validate_column_progression_and_row_field_invariance_only': True,
            'unique_pure_index_axis_pair': all(len(rows) == 1 for rows in axes.values()),
            'reflected_field_semantics_or_world_units_verified': False}


def main():
    receipt, _, _ = exact_source()
    raw, _ = bounded(PRIVATE / 'runs' / DELTA / 'child.log', 64 * 1024)
    require(sha256(raw).hexdigest() == DELTA_SHA, 'poco_grid_exact_owner_delta_changed')
    observed = {row['owner']: row for row in json.loads(raw)['physical_followup_candidates']}
    prior, _ = bounded(PRIVATE / 'runs/paldea-violet-poco-terrain-root-01/child.log', 64 * 1024)
    require(sha256(prior).hexdigest() == ROOT_RECEIPT_SHA, 'poco_grid_exact_root_receipt_changed')
    baseline = json.loads(prior)['decoded_terrain_member']
    require(baseline['decoded_sha256'] == ROOT_SHA, 'poco_grid_exact_root_baseline_changed')
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(IMAGE.resolve(strict=True) == IMAGE and sha256(index).hexdigest() == receipt['bound_sha256']['source_romfs_index'],
            'poco_grid_native_romfs_index_changed')
    stamp = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 17
    paths = [root_path(*tile) for tile in TILES]
    sources = archive_members(IMAGE, stamp[0], {fnv(path) for path in paths}, budget)
    samples, leaves = [], []
    total = 0
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        for tile, path in zip(TILES, paths, strict=True):
            owner = flatten(path)
            source = observed[owner]
            span = (source['archive_interval_start'], source['retained']['indexed_interval_bytes'])
            require(sources[fnv(path)] == [owner] and source['both_runs_complete_indexed_interval'] is True
                    and 0 < span[1] <= 32 * 1024 and archive.packs.get(fnv(owner)) == span,
                    'poco_grid_exact_repeated_owner_changed')
            _, _, members = archive.read_pack(owner, maximum_width=span[1])
            require(fnv(path) in members, 'poco_grid_exact_member_missing_from_pack')
            entry, payload, refusal = read_member(archive, owner, fnv(path), ROOT_LIMIT)
            require(not refusal and len(payload) == entry['decoded_size_declared']
                    and (tile != (0, 0) or entry == baseline), 'poco_grid_exact_root_decode_refused')
            samples.append(root_lanes(payload, budget))
            leaves.append(dict(entry, tile_indices=tile, canonical_path=path))
            total += span[1]
        require(archive.total_read == total, 'poco_grid_pack_read_budget_changed')
    require(source_stamp(IMAGE) == stamp, 'poco_grid_original_romfs_changed')
    print(json.dumps({'exact_admitted_terrain_roots': leaves, 'original_pack_bytes_read': total,
                      'baseline_root_receipt_sha256': ROOT_RECEIPT_SHA, 'index_grid': grid_matches(samples),
                      'specific_poco_path_player_tile_verified': False}, allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'poco_grid_probe_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
