"""Audit sealed room checkpoints and stage recursive SubScene imports privately."""

from pathlib import Path

import DU_interiors as du
import DY_city_people as dy
import EA_area_zero_rooms as ea
import EB_dlc_rooms as eb
import EH_academy_rooms as eh
import KA_bedroom as ka
from DU_interiors import ce, towns

FINAL = ce.PRIVATE / 'kn-03'


def checkpoints():
    for base, rooms in [(du.PRIVATE / 'rooms-01', du.ROOMS), (ce.PRIVATE / 'chatgpt/DY/shops-01', dy.ROOMS),
                        (ea.PRIVATE / 'rooms-01', ea.ROOMS), (eh.BASE, eh.rooms()),
                        (eb.ROOT / 'rooms', eb.ROOMS), (eb.ROOT / 'rooms', {eb.ACADEMY: eb.BATTLE})]:
        for room, area in rooms.items():
            yield room, area, base / area


def finish_room(area, room, files, row, sources, stock, *, output=None):
    """Complete each room's reference closure with real mounted members, then verify from disk."""
    import FO_refcheck as fo
    dest = (output or FINAL) / area
    queue = list(files)
    while queue:
        logical = queue.pop()
        if Path(logical).suffix not in fo.REFS:
            continue
        for ref in fo.references(logical, files[logical]):
            candidates = fo.candidates(logical, ref)
            if any(c in files for c in candidates):
                continue
            for base in sources:
                found = next((c for c in candidates if ka.long(base / c).is_file()), None)
                if found:
                    files[found] = ka.long(base / found).read_bytes()
                    queue.append(found)
                    break
            else:
                if not any(c in stock for c in candidates):
                    raise ValueError(f'{area}: {logical} -> {ref}')
    du.publish(dest, files, dict(room=room, audit=row))


def final_stage():
    import FO_refcheck as fo
    import EK5_stage as ek
    import JN_house_run as jn
    from DY_mesagoza import STAGE as city
    stock = fo.default_stock()
    contacts = ce.PRIVATE / 'kn-contacts-01'
    du.stage_doors(eh.pairs(), folder=contacts, prefix='eh_door')
    base = ce.BASE / ce.MOD
    sources = [contacts/'romfs', du.PRIVATE/'contacts-03/romfs', city/ce.MOD, ea.CONTACTS/'romfs',
               *(p/'romfs' for p in (eb.ROOT/'contacts').iterdir()), base]
    rows = []
    routes = eh.pairs()
    gym_leaders = du.door_pairs()[1]
    for room, area, original in checkpoints():
        dest = FINAL / area
        if not dest.exists():
            old = (ce.read_json(original/'manifest.json') if (original/'manifest.json').exists() else {})
            ends = old.get('endpoints')
            if ends is None:
                ends = ([ce.source_routes()[0]['academy'][1], *[p[0] for p in routes.values()]]
                        if room == eh.HALL else [routes[room][1]])
            opts = {}
            leaders = gym_leaders if room in du.ROOMS else {}
            if room in eb.ROOMS:
                opts = dict(render=eb.render, light_loader=eb.lighting)
                if area == eb.BATTLE:
                    leaders = {k:v['court'] for k,v in eb.actors().items()}
            files, report = du.room_files(room, ends, leaders, area=area, **opts)
            if room in ea.ROOMS:
                ea.local_lights(room, files)
            if area in (eb.BATTLE, eb.ROOMS[eb.ACADEMY]):
                from W6C_build import court_container_files, court_container_link
                files.update(court_container_files(area))
                root = du.scene.parse(files[ce.root_path(area)])
                link = court_container_link(area)
                root['deps'].append(link)
                root['objects'].append(du.scene.subscene(link))
                ce.put_scene(files, ce.root_path(area), ce.encode_scene(root))
            if room == eh.HALL:
                leaf = ce.leaf_path(area)
                old_doors = du.scene.parse((ce.LEGACY_BASE/ce.MOD/leaf).read_bytes())['objects']
                doors = du.scene.parse((contacts/'romfs'/leaf).read_bytes())['objects']
                ce.put_scene(files, leaf, ce.leaf(old_doors + doors))
            before = old.get('scenes')
            catalog = du.inventory()['scenes']
            lookup = {v['stored']: k for k,v in catalog.items()}
            obj = report['scenes'][0]
            if before is None:
                before = [obj, *(catalog[k]['stored'] for k in catalog[lookup[obj]]['links']
                                 if k.endswith(('_lamp_daytime.trscn','_blackboard01_0.trscn','_curtain01_0.trscn')))]
            reachable = set()
            def walk(key):
                for link in catalog[key]['links']:
                    if link not in reachable:
                        reachable.add(link)
                        walk(link)
            for p in before:
                walk(lookup[p])
            extra = [p for p in report['scenes'] if p not in before]
            objects, _ = du.render_paths(room, extra, du.parsed)
            def names(paths):
                return [Path(lookup[p]).stem for p in paths]
            row = dict(room=room, area=area, missing=sorted(Path(k).stem for k in reachable
                       if catalog[k]['stored'] not in before), extra=names(extra),
                       omitted=names(p for p in before if p not in report['scenes']),
                       added=sum(bool(towns._types(o) & towns.MODEL_KINDS) for o in objects))
            finish_room(area, room, files, row, sources, stock)
            with Path('D:/Games/Paldea/temp/progress-KN.txt').open('a') as log:
                print('kn-03', area, row['added'], 'render objects added', file=log)
        rows.append(du.checked_files(dest)['audit'])
    for i in range(2, 6):
        area = f'p1_ce{i:02}'
        row = dict(room='CE service room', area=area, extra=[], added=0)
        if not (FINAL/area).exists():
            files = {p: (base/p).read_bytes() for p in ce.aliases(ce.root_path(area))}
            finish_room(area, row['room'], files, row, [base], stock)
        rows.append(row)
    area = ek.HOUSE
    row = dict(room=ek.ROOM, area=area, extra=[], added=0)
    _, opening = du.render_roots(ek.ROOM)
    catalog = du.inventory()['scenes']
    expected_paths = {catalog[du.bz.ROOM + ka.SUBS[key]]['stored'] for key in ka.OPENING}
    if set(opening[1:]) != expected_paths:
        raise ValueError('Recursive house import differs from the KA opening selection')
    if not (FINAL/area).exists():
        files = ka.staged('wc')
        expected = ka.house(jn.house_body(), 'wc', ka.sv_objects(ka.OPENING, True))
        assert all(files[p] == expected for p in ce.aliases(ce.root_path(area)))
        finish_room(area, ek.ROOM, files, row, [ek.ROMFS], stock)
    rows.append(row)
    shared = {}
    for row in rows:
        area = row['area']
        manifest = du.checked_files(FINAL / area)
        for name, entry in manifest['files'].items():
            if shared.setdefault(name, entry) != entry:
                raise ValueError(f'{area}: room layers disagree on {name}')
        files, _ = fo.layers_from_roots([FINAL/area/'romfs'])
        result = fo.check(files, stock)
        if result['missing_refs'] or result['unreadable']:
            raise ValueError(f'{area}: {result["rows"][:2]}, {result["unreadable"][:2]}')
        row.update(fo_missing=result['missing_refs'], references=result['references'])
    out = FINAL/'fo-rooms.json'
    data = ce.json_bytes(rows)
    if out.exists():
        assert out.read_bytes() == data
    else:
        out.write_bytes(data)
    return rows


if __name__ == '__main__':
    print(len(final_stage()), 'verified room checkpoints')

