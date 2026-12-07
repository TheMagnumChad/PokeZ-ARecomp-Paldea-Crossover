"""Project decoded Violet Fly coordinates into inactive native Travel Spots row plans."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from math import dist, isfinite
import re
from struct import pack

from O_catalogue import read_pinned
from O_closed_anchors import PRIVATE, write_private
from O_tile_places import tile


W4 = 'claude2/w4-staging'
FIELD_AREAS = ('p1_0501', 'p1_s1a1', 'p1_mesa')


def cached(relative):
    return json.loads((PRIVATE / relative).read_bytes())


def plan(source, xyz):
    slug = source.removeprefix('ScenePoint_').casefold()
    if not re.fullmatch(r'[a-z0-9_]{1,48}', slug) or not all(isfinite(v) for v in xyz):
        raise ValueError('Malformed Fly identity or coordinate')
    point = 'p1_fly_' + slug
    label = 'PLACENAME_' + point
    return {'jump_detail_string_slots': {'0': point, '1': None}, 'jump_detail_native_xyz_slot_2': None,
            'source_float32_sha256': sha256(pack('<3f', *xyz)).hexdigest(),
            'building_string_slots': {'2': label, '4': label, '9': point},
            'fly_flag': None, 'marker_and_name': None, 'active': False}


def build(centers=None):
    opening = read_pinned('chatgpt/O/tile_catalogue_01.json',
                          '755d54744da00360d88aa2677ee408e9b30807c77f6c5b688d2910af1b8bcbf2')
    collection = read_pinned('claude2/W4-scene-points-fly.json',
                             'dad0c6f9d51e16cee5b1849ab73a3a700480ef9bae4f9436714568cb9ef90999')
    towns = read_pinned(f'{W4}/towns-summary.json', 'f067c0e1b43baae3834bf79414fe2a9a47eaf4e45b6b79575d2d6715ab63bcab')
    evidence = read_pinned('claude2/W4-event-census-01.json',
                          '97ef79a8698d08acb2f8b67b769de54213160aa09594a2988dcbeb6aa37976ba')
    flags = read_pinned('claude2/W7-violet-flag-inventory-01.json',
                        'c3d37c120e1f41a37e17a5e5b2058456ca3dee9ec216d211f03801ff95377e46')['names']
    eligible_flags = {name for name in flags if name.startswith(('FSYS_YMAP_FLY_', 'FSYS_YMAP_POKECEN_'))}
    staged = {town['area']: set(town['tiles']) for town in towns if town.get('area')}
    for area in FIELD_AREAS:
        staged[area] = set(cached(f'{W4}/{area}/overlay/overlay-manifest.json')['tiles'])
    result = []
    for scene, entries in collection.items():
        for row in entries:
            source, xyz = row['name'], row['xyz']
            slug = source.removeprefix('ScenePoint_').casefold()
            region = 'kitakami' if slug.startswith('su1_') else 'blueberry' if slug.startswith('su2_') else 'paldea'
            inferred_tile = tile(xyz[0], xyz[2]) if region == 'paldea' else None
            if region == 'paldea' and row['tile'] != inferred_tile:
                raise ValueError('Unexpected exact Paldea terrain tile')
            spelling = 'FSYS_YMAP_FLY_' + slug.upper()
            anchors = [{'name': a['name'], 'distance_xz': round(dist((xyz[0], xyz[2]), (a['xyz'][0], a['xyz'][2])), 3)}
                       for a in opening['anchors'] if region == 'paldea' and a['tile'] == inferred_tile]
            result.append({'region': region, 'source_scene': scene, 'source_point': source, 'source_xyz': xyz,
                           'paldea_tile': inferred_tile, 'staged_area_tile_matches': sorted(
                               area for area, tiles in staged.items() if inferred_tile in tiles),
                           'signed_anchor_proximity': anchors, 'literal_flag_spelling_candidate': (
                               spelling if spelling in eligible_flags else None),
                           'native_row_plan': plan(source, xyz) if region == 'paldea' else None})
    if len(result) != 66 or len({row['source_point'] for row in result}) != 66:
        raise ValueError('Source resident Fly point count changed')
    points = [row for row in evidence if re.search(r'poke.?cen', row.get('name', ''), re.I)]
    return {'resident_landings': result, 'scene_center_point_candidates': centers,
            'center_census_object_candidates': points, 'unjoined_flag_inventory': sorted(eligible_flags),
            'mount_ready': False}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--with-town-census', action='store_true')
    args = parser.parse_args()
    extra = cached('chatgpt/U/town_center_points.json') if args.with_town_census else None
    output = build(extra)
    name = 'fly_row_plan_02.json' if extra is not None else 'fly_row_plan_01.json'
    print(json.dumps({'counts': Counter(r['region'] for r in output['resident_landings']),
                      'sha256': write_private('U', name, output)}))
