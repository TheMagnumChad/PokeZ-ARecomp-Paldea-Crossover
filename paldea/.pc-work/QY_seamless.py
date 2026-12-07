"""Release-only in-place service contacts for the 44 audited Paldea stub pairs."""
import argparse
import json
import math
from pathlib import Path
import re

import CE_transitions as ce
import CH_native as ch
import HC_shop_menus as hc
import HM_shops2 as hm
import W25C_menu as menu
import W6C_trigger as trigger

ROOT = ce.PRIVATE / 'qy/services-03'
RELEASE_WORLD = 'p1_wrlv'
BASE = 'mods/qy-services/romfs'
TRIG = ch.w6.MAP_TRIGGER
ROOM_PATH = re.compile(r'(?:^|/)(p1_(?:ce0[2-5]|dm[0-3][0-9]))(?:/|_)')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def source_points(receipt):
    import DU_interiors as du
    import DY_city_people as dy

    actual, stores = dy.shops()
    catalog = ce.read_json(hc.DY_BASE / 'manifest.json')
    require(json.loads(ce.json_bytes(stores)) == catalog['menu_stubs'] and len(stores) == 40 and len(actual) == 6,
            'SV storefront census differs from the DY release input')
    require(receipt['dy_manifest'] == ce.digest((hc.DY_BASE / 'manifest.json').read_bytes()),
            'HM contacts were built against a different DY stage')
    store_points = json.loads(ce.json_bytes(hm.storefront_points(stores)))
    hm_points = receipt['points']
    require(store_points == [p for p in hm_points if 'storefront' in p], 'HM storefront locations differ')

    routes, _, _ = ce.source_routes()
    transitions = du.inventory()['transitions']
    by_area = {ce.WORLD: {}, ce.CITY: {}}
    for key, (contact, room) in routes.items():
        if not key.startswith('center-'):
            continue
        area = contact['area']
        # These CE endpoints were placed at Fly markers. Compare against both
        # roles and both talk anchors in the locally audited SV counter census.
        nearby = [p for p in hm_points if p['area'] == area and p['kind'] == 'counter'
                  and math.dist(p['xyz'], contact['xyz']) < 3]
        require(sorted(p['role'] for p in nearby) == ['clerk', 'clerk', 'nurse', 'nurse'],
                f'{key} does not identify one outdoor SV counter')
        require(not any(r.get('source_xyz') and math.dist(r['source_xyz'], contact['xyz']) < 3
                        for r in transitions), f'{key} has a nearby stock scene transition')
        by_area[area][room['area']] = nearby
    require({area: len(rows) for area, rows in by_area.items()} == {ce.WORLD: 2, ce.CITY: 2},
            'CE Center census changed')

    points = store_points + [p for rooms in by_area.values() for rows in rooms.values() for p in rows]
    menus = hc.menus()
    dispatch = {ch.HEAL: 'W25C_qy_center'}
    menus[dispatch[ch.HEAL]] = dict(
        prompt='msg_pokecen_01', options=['msg_select_pokecen_01', 'msg_select_pokecen_06', 'msg_select_pokecen_05'],
        bank='pokemoncenter', speaker=None, base=27500, cancel=True)
    choices = [(27500, ch.HEAL), (27501, ch.MART)]
    # HM has greetings but no mapped inventory for these ingredient categories.
    for i, (key, prompt) in enumerate(sorted(receipt['says'].items())):
        fallback = 'W25C_qy_' + key.removeprefix('HC_SAY_')
        base = 27510 + 10 * i
        menus[fallback] = dict(prompt=prompt, options=['hc_buy', 'hc_quit'], bank=hc.BANK,
                               speaker=None, base=base, cancel=True)
        choices.append((base, key))
        dispatch[key] = fallback
    points = [dict(p, event=dispatch.get(p['event'], p['event'])) for p in points]
    require(len({p['name'] for p in points}) == 56, 'QY contact names collide')
    rooms = {area: sorted(rows) for area, rows in by_area.items()}
    rooms[ce.CITY].extend(f'p1_dm{i:02}' for i in range(len(stores)))
    return points, menus, rooms, choices


def build():
    receipt = hm.check()
    points, menus, rooms, choices = source_points(receipt)
    donor, display = hm.pos_donors()
    files = {
        f'points/{area}.trscn': ce.leaf([
            hm.pos_object(donor, display, p['name'], p['xyz'], p['yaw'], p['size'])
            for p in points if p['area'] == area])
        for area in rooms
    }
    from_hm = {ch.SHOP, ch.LINEUP} | {p for p in receipt['new'] if p.startswith('ik_message/')}
    files.update({p: verified_hm('romfs/' + p, receipt['new'][p]) for p in from_hm})
    stock = trigger.rows(verified_hm('romfs/' + TRIG, receipt['replaced'][TRIG]))
    clothing = {str(menus['W25C_hc_' + style[0]]['base']) for style in hc.CLOTHES.values()}
    results = [r for r in stock if r['kind'] == 10 and r['params'][0:1] == [hc.HOST]
               and r['params'][1:2] and r['params'][1] in clothing]
    require(len(results) == len(clothing), 'Missing HM clothing result dispatch')
    results.extend({'kind': 10, 'params': [hc.HOST, str(result)], 'branches': [
        {'conds': [[ch.FORCE]], 'cmds': [[{'code': 22, 'params': [hc.HOST, event]}]]}]}
        for result, event in choices)
    metadata = dict(kind='qy-seamless-services-03', rooms=rooms, points=points, menus=menus,
                       buys=receipt['buys'], says=receipt['says'], triggers=hm.trigger_rows(points) + results,
                       empty_ingredient_menus=len(receipt['says']), native_verified=False)
    # HM already contains all HC handlers and original shop menus. Validate
    # the additional dispatcher against that exact private event before sealing.
    existing = verified_hm('romfs/' + ch.EVENT, receipt['new'][ch.EVENT])
    menu.patch(existing, {k: v for k, v in menus.items() if k.startswith('W25C_qy_')}, extend=True)
    return files, metadata


def verified_hm(path, sha):
    raw = hc.long(hm.OUT / path).read_bytes()
    require(ce.digest(raw) == sha, f'Changed HM input {path}')
    return raw


def read_stage(root=ROOT):
    receipt = ce.read_json(root / 'manifest.json')
    require(receipt['kind'] == 'qy-seamless-services-03', 'Unexpected QY stage')
    for path, row in receipt['files'].items():
        ce.verified(root / 'romfs' / path, row)
    return receipt


def stage():
    from DU_interiors import publish

    files, metadata = build()
    if ROOT.exists():
        current = read_stage()
        require({k: v for k, v in current.items() if k != 'files'} == json.loads(ce.json_bytes(metadata))
                and {k: v['sha256'] for k, v in current['files'].items()} ==
                {k: ce.digest(v) for k, v in files.items()}, 'QY sealed variant differs')
    else:
        publish(ROOT, files, metadata)
    return metadata


def stub_area(logical, removed):
    match = ROOM_PATH.search(logical)
    return bool(match and match[1] in removed)


def filter_registry(body, removed):
    from W9_flat import Schema
    from W9_flat_write import encode
    from za_academy_area_registry import original_registry

    _, reflection = original_registry()
    schema = Schema(reflection)
    tree = schema.decode(body, enum_names=False)
    names = {r['areaInfo']['areaName'] for r in tree['values']}
    require(removed <= names, 'Composed registry is missing an audited stub')
    tree['values'] = [r for r in tree['values'] if r['areaInfo']['areaName'] not in removed]
    raw = encode(schema, tree)
    require(schema.decode(raw, enum_names=False) == tree, 'QY registry failed readback')
    return raw


def filtered_leaf(raw, points, expected):
    from collections import Counter

    filtered, dropped = hc.filter_doors(raw)
    require(Counter(dropped) == Counter(expected), 'Composed leaf does not match the audited stub pairs')
    scene = ce.scene.parse(filtered)
    scene['objects'].extend(ce.scene.parse(points)['objects'])
    return ce.encode_scene(scene)


def replace(path, raw):
    path.unlink(missing_ok=True)   # packaged files are hardlinks to immutable inputs
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


def mount_contacts(packaged, root, receipt, world=RELEASE_WORLD, *, leaves=None):
    from IT_wrlv import rename
    from W21_inventory import members

    romfs = packaged / 'mods'
    removed = set().union(*receipt['rooms'].values())
    for source, expected in receipt['rooms'].items():
        area = world if source == ce.WORLD else source
        points = (leaves[source] if leaves is not None else
                  (root / 'romfs' / 'points' / (source + '.trscn')).read_bytes())
        if area != source:
            points = rename(points)
        for logical in ce.aliases(ce.leaf_path(area)):
            paths = list(romfs.glob('*/romfs/' + logical))
            require(len(paths) == 1, f'Expected one effective {area} transition scene, found {len(paths)}')
            path, = paths
            replace(path, filtered_leaf(path.read_bytes(), points, expected))
    for logical, path in members(romfs):
        if stub_area(logical.as_posix(), removed):
            path.unlink()
    return removed


def union_triggers(stock, versions, added):
    base = trigger.rows(stock)
    rows = {}
    original = {trigger_key(r): r for r in base}
    for raw in versions:
        version = trigger.rows(raw)
        require(version[:len(base)] == base, 'QY cannot merge a changed stock trigger row')
        for row in version[len(base):]:
            key = trigger_key(row)
            require(original.get(key, row) == row and rows.setdefault(key, row) == row,
                    f'Conflicting release trigger {key}')
    for row in added:
        key = trigger_key(row)
        require(key not in original and rows.setdefault(key, row) == row, f'Conflicting QY trigger {key}')
    return trigger.append(stock, list(rows.values()))


def trigger_key(row):
    return row['kind'], tuple(row['params'] or ())


def shop_tables(shop, lineup, source, buys, extra=None):
    extra = extra or {}
    prefixes = tuple(row[0] for row in buys.values())
    rows = {}
    for name, items in ch.lineup_rows(source):
        name = name.removesuffix('_lineup')
        if name.startswith(prefixes):
            rows[name] = [(item, sort) for item, sort, _ in items]
    require(not rows.keys() & extra.keys(), 'RL duplicates a QY shop lineup')
    rows.update(extra)
    require(rows and all(any(key.startswith(p) for key in rows) for p in prefixes), 'QY buy lineup missing')
    return hc.add_shops(shop, lineup, rows)


def mount_events(packaged, root, receipt, extra=None):
    mods = packaged / 'mods'

    def holders(logical):
        return sorted(mods.glob('*/romfs/' + logical))

    def single(logical):
        paths = holders(logical)
        versions = {p.read_bytes() for p in paths}
        require(len(versions) == 1, f'Missing or conflicting release input {logical}')
        return versions.pop()

    def install(logical, body):
        for path in holders(logical):
            path.unlink()
        replace(packaged / BASE / logical, body)

    body = single(ch.EVENT)
    buys = {key: tuple(row) for key, row in receipt['buys'].items()}
    event = menu.patch(hc.event_block(body, buys, receipt['says']), receipt['menus'], extend=True)
    triggers = union_triggers(ch.w6._za(TRIG), [p.read_bytes() for p in holders(TRIG)], receipt['triggers'])
    source = (root / 'romfs' / ch.LINEUP).read_bytes()
    shop, lineup = shop_tables(single(ch.SHOP), single(ch.LINEUP), source, buys, extra)
    install(ch.EVENT, event)
    install(TRIG, triggers)
    install(ch.SHOP, shop)
    install(ch.LINEUP, lineup)
    for logical in receipt['files']:
        if logical.startswith('ik_message/'):
            install(logical, (root / 'romfs' / logical).read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('stage', 'check'))
    action = parser.parse_args().action
    receipt = stage() if action == 'stage' else build()[1]
    print(f'QY: {sum(map(len, receipt["rooms"].values()))} stub pairs, {len(receipt["points"])} local contacts')


if __name__ == '__main__':
    main()
