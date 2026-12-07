"""Direct RF estate and beach QA checkpoints with the native streamed-root alias."""

from copy import deepcopy
from hashlib import sha256
import json
from math import dist
from pathlib import PurePosixPath
import posixpath

import W6C_trigger as trigger


REVISION = 'uj-02'
APPROACH = 7600
WALL_SECONDS = 1500
ESTATE = 'warp'
BATTLE1 = 'bch'
BATTLE2 = 'b2'
VARIANTS = {ESTATE, BATTLE1, BATTLE2}


def timeline(qf, variant):
    from W6C_run import fight, talk_close

    keys = [key for key in qf._head() if int(key.split(':', 1)[0]) <= 3010]
    keys += talk_close(APPROACH)
    captures = [4000, 5400, 6900, 7590, 7650, 7790, 8030, 8310]
    if variant == ESTATE:
        keys += [f'{frame}:A:8' for frame in range(8450, 12651, 245)]
        captures += [8550, 9050, 9540, 10020, 10510, 11000, 11500, 12100, 12950]
        stop = 13200
    else:
        keys += [f'{frame}:A:8' for frame in range(8450, 10420, 205)]
        keys += fight(10500, 15600)
        keys += [f'{frame}:A:8' for frame in range(15700, 16301, 150)]
        captures += [8560, 8990, 9410, 9800, 10250, 10800, 12100, 14200, 15700, 16200]
        stop = 16500
    return ','.join(keys), captures, stop


def encounter(qf):
    _, event = qf.PK.OK.ek5()
    qf.require(qf.VARIANT in VARIANTS, 'UJ2: expected an RF estate or beach encounter')
    name = qf.NEMONA_ES if qf.VARIANT == ESTATE else event.NEMONA
    report = json.loads((qf.STAGE / 'manifest.json').read_bytes())['report']
    area, actor, _ = report['npcs'][name]
    key = 'land_estate' if qf.VARIANT == ESTATE else 'land_beach'
    position = report['estate_geometry'][key]
    qf.require(area == qf.WORLD and 1.2 <= dist(position, actor) <= 1.55,
               'UJ2: sealed arrival must stand within talk range of the requested Nemona')
    if qf.VARIANT == ESTATE:
        _, clavell, _ = report['npcs'][qf.CLAVELL_ES]
        qf.require(dist(position, clavell) > 2.0, 'UJ2: Clavell is too close to the estate arrival')
    floor = [qf.floor(position[0] + dx, position[2] + dz, actor[1])
             for dx in (-0.4, 0.0, 0.4) for dz in (-0.4, 0.0, 0.4)]
    qf.require(max(abs(y - position[1]) for y in floor) < 0.35,
               'UJ2: heightfield near the encounter no longer supports the arrival')
    return position, name


def root_alias(qf, files, event):
    name = qf.OY.overlay()[0]['scene']
    alias = name.removesuffix('.trscn') + '_0.trscn'
    raw = files[qf.VSA][name]
    root = event.scene.parse(raw)
    pk = qf.PK.staged()
    mounted = {mod: {**pk.get(mod, {}), **files.get(mod, {})} for mod in pk.keys() | files.keys()}
    required = {'npc': f'{qf.WORLD}_ek_npc', 'court': f'{qf.WORLD}_event_battle_area', 'door': 'ce_doors'}
    for kind, stem in required.items():
        dependency, = (d for d in root['deps'] if PurePosixPath(d).stem == stem)
        member = posixpath.normpath(posixpath.join(posixpath.dirname(name), dependency))
        native_member = member.removesuffix('.trscn') + '_0.trscn'
        providers = [tree for tree in mounted.values() if member in tree]
        qf.require(len(providers) == 1 and providers[0].get(native_member) == providers[0][member],
                   f'UJ2: {kind} dependency is missing or its native alias differs')
        qf.require(event.scene.subscene(dependency) in root['objects'], f'UJ2: no live {kind} link in root')
    return alias, raw


def checkpoint(qf, files, value):
    from za_poco_private_destination import jump
    from za_w4_area_layer import route

    position, name = encounter(qf)
    qf.require(value['travel_position'] == position, 'UJ2: plan must land beside the requested Nemona')
    _, event = qf.PK.OK.ek5()
    path = event.w.MAP_TRIGGER
    stock = event.w._za(path)
    original = files[event.MOD][path]
    rows = trigger.rows(original)
    stock_rows = trigger.rows(stock)
    qf.require(rows[:len(stock_rows)] == stock_rows, 'UJ2: stock trigger prefix differs')
    authored = rows[len(stock_rows):]
    poco, = (r for r in authored if r['kind'] == 1 and r['params'] == [qf.PK.NEMONA_PO])
    target, = (r for r in authored if r['kind'] == 1 and r['params'] == [name])
    group, = poco['branches'][0]['cmds']
    qf.require(group[-1]['code'] == 6 and group[-1]['params'][0] == qf.WORLD
               and [float(v) for v in group[-1]['params'][1:4]] == position,
               'UJ2: original RF hop must agree with the direct encounter destination')
    seed = [c for c in group[:-1] if c['code'] != 3]
    qf.require(seed and seed[0] == event.setflag(qf.PK.MET) and all(c['code'] in (8, 9, 10) for c in seed),
               'UJ2: unexpected effects in the original RF checkpoint')

    def branch_for(conditions):
        branches = [b for b in target['branches'] if b['conds'] == event.branch(conditions)['conds']]
        qf.require(len(branches) == 1, 'UJ2: expected exactly one original encounter branch')
        return branches[0]

    if qf.VARIANT == ESTATE:
        branch = branch_for([event.off(qf.ESTATE_MET)])
        qf.require(event.setflag(qf.ESTATE_MET) not in seed, 'UJ2: greeting must start with the estate flag unset')
    elif qf.VARIANT == BATTLE1:
        first = branch_for([event.on(event.GRANTED), event.off(qf.BEACH_INTRO)])
        qf.require(event.setflag(event.GRANTED) in seed and event.setflag(qf.BEACH_INTRO) in first['cmds'][0],
                   'UJ2: first battle must grant the starter and consume its intro guard')
        branch = deepcopy(first)
        branch['conds'] = event.branch([event.off(event.GRANTED), event.off(qf.BEACH_INTRO)])['conds']
        target['branches'].insert(0, branch)
    else:
        first = branch_for([event.on(event.RESULT), event.on(event.WON)])
        qf.require(event.setflag(event.RESULT) in seed and event.setflag(event.WON) in seed
                   and any(c['code'] == 23 for c in first['cmds'][0]),
                   'UJ2: second battle must seed the win and reach the original stand-in rematch')
        branch = deepcopy(first)
        branch['conds'] = event.branch([event.off(event.RESULT)])['conds']
        target['branches'].insert(0, branch)
    commands, = branch['cmds']
    commands[:0] = seed
    revised = trigger.append(stock, authored)
    qf.require(trigger.rows(revised) == rows, 'UJ2: direct encounter table failed readback')
    travel = route(qf.WORLD, position)[jump.PATH]
    alias, root = root_alias(qf, files, event)
    files[qf.VSA][alias] = root
    return (path, revised), (jump.PATH, travel), {
        'revision': REVISION, 'source_stage': qf.STAGE.name, 'variant': qf.VARIANT, 'entry': qf.WORLD,
        'actor': name, 'native_root_sha256': sha256(root).hexdigest(),
        'trigger_sha256': sha256(revised).hexdigest(), 'travel_sha256': sha256(travel).hexdigest(),
    }
