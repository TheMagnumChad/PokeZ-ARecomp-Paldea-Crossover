"""Read SV Center service anchors and Mart rows from the selected local data."""

from collections import Counter
from hashlib import sha256
from math import atan2
from zipfile import ZipFile

import BZ_transitions as source_scene
from BI_items import SV_ITEMS, read_members
from W4_collider_convert import chain_matrix
from W9_flat import Schema

FIELD = 'world/scene/parts/field/'
WORLD_NPC = FIELD + 'streaming_event/world_npc_/world_npc_0.trscn'
KITAKAMI = FIELD + 'streaming_event/su1_world_pokemoncenter_/su1_world_pokemoncenter_0.trscn'
SHOP = 'world/data/ui/shop/'
FRIENDLY = SHOP + 'friendlyshop/'
SHOP_TABLES = (
    SHOP + 'shop_data/shop_data_array',
    FRIENDLY + 'friendlyshop_data/friendlyshop_data_array',
    FRIENDLY + 'friendlyshop_lineup_data/friendlyshop_lineup_data_array',
)
KINDS = {
    'pokecen_woman': 'nurse',
    'shop_man': 'clerk',
    'pokecen_recovery_machine_base': 'machine',
    'pos_talk_kaifuku': 'heal_talk',
    'pos_talk_kaifuku_1': 'heal_talk',
    'pos_talk_shop': 'mart_talk',
    'pos_talk_shop_1': 'mart_talk',
}


def scene_paths():
    def scene(folder, stem):
        return FIELD + f'{folder}/{stem}_/{stem}_0.trscn'

    candidates = {KITAKAMI, WORLD_NPC, scene('unity_output', 'c01_both_01_field_streaming_l')}
    candidates.update(scene('unity_output', f'ter_{x:02}_{z:02}_streaming_l')
                      for x in range(10) for z in range(10))
    candidates.update(scene('unity_output_2', f'ter_2{x}_{z:02}_streaming_{band}')
                      for x in range(4) for z in range(4) for band in ('s', 'm'))
    candidates.update(scene('unity_output_2', f'{stem}_streaming_{band}')
                      for stem in ('town_city_field', 'cave_01_field', 'cave_02_field')
                      for band in ('s', 'm'))
    return sorted(candidates)


def compass_members(path, candidates):
    from violet_compass_fixed_symbol_inventory import ZIP_SHA

    with path.open('rb') as stream:
        from hashlib import file_digest
        digest = file_digest(stream, 'sha256').hexdigest()
        if digest != ZIP_SHA:
            raise ValueError('Expected the supplied Compass Violet Standalone 2.1.1.1 ZIP')
        with ZipFile(stream) as archive:
            names = set(archive.namelist())
            members = {key: archive.read('romfs/' + key)
                       for key in candidates if 'romfs/' + key in names}
    return digest, members


def anchors(body):
    def visit(node, chain=(), parents=()):
        kind = node['type']
        if kind in ('trinity_ObjectTemplate', 'trinity_SceneObject'):
            table = source_scene.reader(node['payload']).root
            name = source_scene.string(table, 0)
            pose = source_scene.srt(table, kind)
            if pose is not None:
                chain = (pose, *chain)
            parents = (*parents, name)
            role = KINDS.get(name)
            if role and chain:
                matrix = chain_matrix(chain)
                yield {'role': role, 'object': name, 'parent': '/'.join(parents[:-1]),
                       'source_xyz': [round(row[3], 5) for row in matrix],
                       'yaw': round(atan2(matrix[0][2], matrix[2][2]), 7)}
        for child in node['children']:
            yield from visit(child, chain, parents)

    return [row for root in source_scene.scene.parse(body)['objects'] for row in visit(root)]


def sites(source):
    out = []
    for path, data in sorted(source.items()):
        if not any(key.encode() in data for key in KINDS):
            continue
        by_parent = {}
        for row in anchors(data):
            by_parent.setdefault(row['parent'], []).append(row)
        for parent, rows in by_parent.items():
            staff = {r['role'] for r in rows}
            if not staff.intersection({'nurse', 'clerk', 'machine'}):
                continue
            if path == KITAKAMI:
                area = 'p1_dlc1'
            elif 'unity_output_2' in path:
                area = 'p1_dlc2'
            elif path == WORLD_NPC:
                area = 'p1_zero'
            elif '/c01_both_01_' in path:
                area = 'p1_msc1'
            else:
                area = 'p1_wrld'
            expected = {'nurse', 'clerk'} if area in ('p1_wrld', 'p1_msc1') else (
                {'nurse'} if area == 'p1_dlc1' else {'machine'})
            if staff.intersection({'nurse', 'clerk', 'machine'}) != expected:
                raise ValueError(f'Incomplete service placement at {path}: {parent}')
            for role in sorted(expected):
                placed, = (r for r in rows if r['role'] == role)
                talk = [r['source_xyz'] for r in rows if r['role'] == (
                    'mart_talk' if role == 'clerk' else 'heal_talk')]
                if not talk:
                    raise ValueError(f'Service lacks a talk anchor at {path}: {parent}')
                out.append(dict(placed, area=area, scene=path, talk=talk))
    keys = [(r['area'], r['parent'], r['role']) for r in out]
    if len(set(keys)) != len(keys):
        raise ValueError('SV service IDs collide')
    return sorted(out, key=lambda r: (r['area'], r['parent'], r['role']))


def ground(area, x, y, z, lift=0.):
    from W4_streamed_world import ground_point

    if area == 'p1_zero':
        return [x, round(y + lift, 3), z]
    if area in ('p1_dlc1', 'p1_dlc2'):
        from W4D_dlc_world import sample
        height = sample(area, x, z)['y']
        return [x, round((height if abs(height - y) <= .25 else y) + lift, 3), z]
    return list(ground_point(x, z, lift=lift, source_y=y, tol=.25, models=False))


def mart(source, layer=None):
    paths = [stem + ext for stem in (*SHOP_TABLES, SV_ITEMS) for ext in ('.bin', '.bfbs')]
    raw = read_members(source.romfs, paths)
    selected = raw | ({key: layer.read(key) for key in paths if key in layer.members()} if layer else {})

    def decode(files):
        shop, friendly, lineup = (Schema(files[stem + '.bfbs']).decode(
            files[stem + '.bin'], enum_names=False)['values'] for stem in SHOP_TABLES)
        shop_id, = (row['shopid'] for row in shop if row['shopid'] == 'shop00' and row['shopkind'] == 1)
        key, = (row['lineup'] for row in friendly if row['id'] == shop_id)
        prices = {row['Id']: row['Price'] for row in Schema(files[SV_ITEMS + '.bfbs']).decode(
            files[SV_ITEMS + '.bin'], enum_names=False)['values']}
        items = sorted((row for row in lineup if row['lineupid'] == key), key=lambda row: row['sortnum'])
        if not items or len({r['item'] for r in items}) != len(items) or len({r['sortnum'] for r in items}) != len(items):
            raise ValueError('SV Mart lineup keys or sort order changed')
        result = {}
        for row in items:
            badge = row['gym_badge_num']
            flag = None
            if (badge == 0 and row['item_condkind'] == 0 and not row['item_condvalue']
                    or 1 <= badge <= 8 and row['item_condkind'] == 3 and row['item_condvalue'] == f'BADGE{badge}'):
                pass
            elif badge == 0 and row['item_condkind'] == 1 and row['item_condvalue'].startswith(('FEVT_', 'FSYS_')):
                flag = row['item_condvalue']
            else:
                raise ValueError(f'Unsupported Mart gate for item {row["item"]}')
            result[row['item']] = {'sort': row['sortnum'], 'badges': badge, 'flag': flag,
                                   'sv_price': prices[row['item']]}
        return result

    before, after = decode(raw), decode(selected)
    differences = {'added': sorted(after.keys() - before.keys()), 'removed': sorted(before.keys() - after.keys()),
                   'badge_changes': {i: [before[i]['badges'], after[i]['badges']]
                                     for i in sorted(before.keys() & after.keys())
                                     if before[i]['badges'] != after[i]['badges']},
                   'price_changes': {i: [before[i]['sv_price'], after[i]['sv_price']]
                                     for i in sorted(before.keys() & after.keys())
                                     if before[i]['sv_price'] != after[i]['sv_price']}}
    return after, differences, {key: sha256(raw[key]).hexdigest() for key in paths}


def census(source, layer=None, scene_fixture=None):
    from W4_area_import import SV_SOURCE, resolve

    if source != SV_SOURCE:
        raise ValueError('CH and W4 must use the same local SV source')
    paths = scene_paths()
    stock = {}
    for idx in range(0, len(paths), 24):
        for path, (_, body, error) in resolve(paths[idx:idx + 24], limit=240 << 20).items():
            if body is not None:
                stock[path] = body
            elif error != 'no_unique_owner_pack':
                raise ValueError(f'Service scene could not be read: {path}: {error}')
    if not {KITAKAMI, WORLD_NPC} <= stock.keys():
        raise ValueError('Missing an SV service scene root')
    digest, overlays = None, {}
    if scene_fixture is not None:
        if source.edition != 'violet' or source.game is not None or layer is None:
            raise ValueError('The Compass scene archive is only supported for the Violet QA fixture')
        digest, overlays = compass_members(scene_fixture, [*paths, WORLD_NPC.replace('_0.trscn', '_1.trscn')])
        if overlays.get(WORLD_NPC) != overlays.get(WORLD_NPC.replace('_0.trscn', '_1.trscn')):
            raise ValueError('Compass world_npc scene aliases disagree')
    rows = sites(stock | {k: overlays[k] for k in stock.keys() & overlays.keys()})
    counts = Counter((r['area'], r['role']) for r in rows)
    if not all(any(a == area for a, _ in counts) for area in ('p1_wrld', 'p1_dlc1', 'p1_dlc2')):
        raise ValueError('Coverage is missing a required SV region')
    for row in rows:
        row['za_xyz'] = ground(row['area'], *row['source_xyz'])
    items, delta, table_hashes = mart(source, layer)
    hashes = {path: sha256(overlays.get(path, stock[path])).hexdigest()
              for path in {r['scene'] for r in rows}}
    return rows, items, {'compass': layer.identity() if layer else None, 'compass_sha256': digest, 'mart_changes': delta,
                         'sv_shop_stock_sha256': table_hashes, 'sv_scenes_sha256': hashes,
                         'compass_members_sha256': {p: sha256(b).hexdigest() for p, b in overlays.items()}}
