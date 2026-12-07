"""Verify the private Z-A bedroom payload and the native read ranges it received."""

from argparse import ArgumentParser
from collections import defaultdict
import json

from run_unified_za_qa import P, sha256
from violet_scene_bedroom_hotel_stage import NAME as RENDERER
from violet_scene_bedroom_upper_floor_stage import NAME as FLOOR
from violet_scene_station_assets import (BEDROOM_ADDITIVE_COLLISION_INGREDIENT, BEDROOM_FULL_COLLISION_INGREDIENT,
                                         BEDROOM_STAIR_ROUTE_INGREDIENT, LAYER)
from za_native_bedroom_door_stage import ALIGNED, GROUND_SEAM, NAME as DOOR, STAIR_HEAD
from za_native_scene_delivery import QA, contiguous_coverage, ingredient
from za_native_trace_packs import trace_path, trace_rows


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    preview_run = 'hotel-bedroom-mother-preview-01'
    stock_friend_runs = ('hotel-bedroom-stock-friend-01', 'hotel-bedroom-stock-friend-02')
    quiet_runs = ('hotel-bedroom-quiet-s1-01', 'hotel-bedroom-quiet-pair-01', 'hotel-bedroom-full-quiet-01',
                  'hotel-bedroom-full-reload-01', preview_run)
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('run', choices=('hotel-bedroom-render-01', 'hotel-bedroom-upper-entry-01',
                                        'hotel-bedroom-upper-entry-02', 'hotel-bedroom-stair-route-01', STAIR_HEAD,
                                        'hotel-bedroom-large-s1-01', 'hotel-bedroom-add-s2-01',
                                        'hotel-bedroom-s1-control-01', 'hotel-bedroom-s1-s2-01', 'hotel-bedroom-ground-s1-01',
                                        'hotel-bedroom-ground-s1-s2-01',
                                        'hotel-bedroom-three-parts-01', *stock_friend_runs, *quiet_runs))
    args = parser.parse_args()
    root = QA / args.run
    job = P / 'private/runs' / f'paldea-unified-violet-bedroom-{args.run.removeprefix("hotel-bedroom-")}'
    if args.run == 'hotel-bedroom-render-01':
        job = P / 'private/runs/paldea-unified-violet-bedroom-hotel-render-01'
    runner = read_json(job / 'profile.json')
    native = read_json(root / 'receipt.json')
    if (runner['status'] != 'passed' or not runner['lease_released'] or not runner['all_children_exited']
            or not all(native[key] for key in ('known_host_and_game_library', 'staged_romfs_mounted',
                                               'game_render_series_complete', 'source_romfs_unchanged'))):
        raise ValueError('Use a completed verified private native bedroom replay.')
    renderer = read_json(ingredient(RENDERER) / 'receipt.json')['files']
    rows = renderer.copy()
    if args.run.startswith('hotel-bedroom-upper-entry-'):
        rows += read_json(ingredient(FLOOR) / 'receipt.json')['files']
        rows.append(read_json(ingredient(ALIGNED if args.run.endswith('-02') else DOOR) / 'receipt.json'))
    elif args.run in ('hotel-bedroom-stair-route-01', STAIR_HEAD, 'hotel-bedroom-add-s2-01'):
        rows += read_json(ingredient(BEDROOM_STAIR_ROUTE_INGREDIENT) / 'receipt.json')['files']
        door = ALIGNED if args.run == 'hotel-bedroom-stair-route-01' else STAIR_HEAD
        rows.append(read_json(ingredient(door) / 'receipt.json'))
        if args.run == 'hotel-bedroom-add-s2-01':
            rows += read_json(ingredient(BEDROOM_ADDITIVE_COLLISION_INGREDIENT) / 'receipt.json')['files']
    elif args.run in ('hotel-bedroom-large-s1-01', 'hotel-bedroom-s1-control-01', 'hotel-bedroom-s1-s2-01',
                      'hotel-bedroom-ground-s1-01', 'hotel-bedroom-ground-s1-s2-01', 'hotel-bedroom-three-parts-01',
                      *stock_friend_runs, *quiet_runs):
        from violet_scene_bedroom_full_collision_stage import staged_section
        from violet_scene_bedroom_upper_floor_stage import STOCK_COLLIDER

        row, _ = staged_section(1)
        door = GROUND_SEAM if (args.run.startswith('hotel-bedroom-ground-') or args.run in quiet_runs
                              or args.run in stock_friend_runs) else STAIR_HEAD
        rows.extend((dict(row, logical_path=STOCK_COLLIDER, relative_file=(LAYER / STOCK_COLLIDER).as_posix()),
                     read_json(ingredient(door) / 'receipt.json')))
        if args.run in ('hotel-bedroom-s1-s2-01', 'hotel-bedroom-ground-s1-s2-01', quiet_runs[1], *stock_friend_runs):
            rows += read_json(ingredient(BEDROOM_ADDITIVE_COLLISION_INGREDIENT) / 'receipt.json')['files']
        if args.run == 'hotel-bedroom-three-parts-01' or args.run in quiet_runs[2:]:
            rows += read_json(ingredient(BEDROOM_FULL_COLLISION_INGREDIENT) / 'receipt.json')['files']
        if args.run in quiet_runs:
            from za_native_hotel_npc_empty import NAME as EMPTY_HOTEL

            rows += read_json(ingredient(EMPTY_HOTEL) / 'receipt.json')['files']
        if args.run in stock_friend_runs:
            from za_native_hotel_npc_subset import NAME as SUBSET_HOTEL

            rows += read_json(ingredient(SUBSET_HOTEL) / 'receipt.json')['files']
        if args.run == preview_run:
            from violet_mother_preview_scene import MODEL_INGREDIENT, NAME as MOTHER_PREVIEW

            preview_file, = read_json(ingredient(MOTHER_PREVIEW) / 'receipt.json')['files']
            previous, = (index for index, row in enumerate(rows) if row['logical_path'] == preview_file['logical_path'])
            rows[previous] = preview_file
            rows += read_json(ingredient(MODEL_INGREDIENT) / 'receipt.json')['files']
    lengths = {row['logical_path'].encode('ascii'): row['size'] for row in rows}
    if len(lengths) != len(rows) or len(renderer) != 443:
        raise ValueError('The verified native bedroom payload inventory changed.')
    spans = defaultdict(list)
    trace = trace_path(root / 'romfs-reads.log')
    with trace.open('rb') as stream:
        for logical, at, width, _ in trace_rows(stream):
            length = lengths.get(logical, 0)
            if 0 <= at < length and width:
                spans[logical].append((at, min(at + width, length)))
    files = []
    for row in rows:
        target = root / 'data' / row['relative_file']
        key = row['logical_path'].encode('ascii')
        length = lengths[key]
        if target.resolve(strict=True) != target or target.stat().st_size != length or sha256(target) != row['sha256']:
            raise ValueError('The mounted bedroom payload differs from its staged receipt.')
        covered = contiguous_coverage(spans[key])
        files.append({'logical_path': row['logical_path'], 'expected_bytes': length, 'native_read_coverage': covered,
                      'complete_native_read_range': covered == length, 'mounted_bytes_sha256': row['sha256']})
    total = sum(row['complete_native_read_range'] for row in files)
    complete_report = {'run': args.run, 'trace_sha256': sha256(trace), 'verified_mounted_files': len(files),
                       'complete_native_read_ranges': total, 'files': files}
    with (root / 'bedroom-native-readback.json').open('x', encoding='utf-8') as output:
        json.dump(complete_report, output, indent=2)
        output.write('\n')
    print(json.dumps({'verified_mounted_files': len(files), 'complete_native_read_ranges': total,
                      'last_payloads': files[-2:] if len(rows) > len(renderer) else []}))


if __name__ == '__main__':
    main()
