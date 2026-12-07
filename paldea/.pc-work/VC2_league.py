"""Stage the League's retail map-change events and localized interview."""
import argparse
import math
from pathlib import Path
from struct import unpack_from
import sys

import VC_league as vc
import VC2_interview as locale
from VC_league import ce, du

STAGE = 'league-03'
STAFF = ('League Gatekeeper', 'league_gatekeeper', 'tr0920_staffm-tr0920_00', None, 0)
GATE_XYZ = [1959.16, 200.22058, -2103.41]
GATE_APPROACH = [1959.723, 200.217, -2104.3]
CONTACTS = (
    ('a_pl02', 'pos_event_a_pl02_front_entrance', vc.INTERVIEW),
    ('a_pl02', 'pos_event_a_pl02_rear_entrance', vc.INTERVIEW),
    ('a_pl11', 'pos_event_a_pl11_front_entrance', vc.CHAMBER),
    ('a_pl11', 'pos_event_a_pl11_rear_entrance', vc.CHAMBER),
)


def text_files():
    return locale.text_files()


def named(room, marker, area, *, yaw, delta=(0, 0, 0), method):
    path = du.event_path(room)
    index, = [i for i, node in enumerate(du.parsed(path)['objects']) if du.towns.root_name(node) == marker]
    point, _ = du.pose(path, (index,))
    return ce.endpoint(area, [a + b for a, b in zip(point, delta, strict=True)], math.radians(yaw), offset=0,
                       evidence=dict(scene=path, name=marker, controller=method, offset=delta))


def contact_box(room, marker, area):
    from W9_flat import Buf

    end = named(room, marker, area, yaw=0, method='main:0.2295')
    node, = [node for node in du.parsed(end['source']['scene'])['objects'] if du.towns.root_name(node) == marker]
    sheet, = [c['payload'] for c in node['children'] if c['type'] == 'trinity_PropertySheet']
    info = du.bz.map_change(du.bz.reader(sheet).root)['scriptInfo']
    if info['generalScriptId'] != 'champ_leaguegate':
        raise ValueError(f'Unexpected Violet League contact owner: {marker}')
    collision, = [o['payload'] for o in node['children'] if o['type'] == 'trinity_CollisionComponent']
    root = Buf(collision)
    collider = root.table(root.deref(root.root().field_at(1)))
    shape = root.table(root.deref(collider.field_at(1)))
    size = unpack_from('<3f', collision, shape.field_at(1))
    if any(not 0 < value <= 100 for value in size):
        raise ValueError(f'Unexpected League contact collider size: {marker}')
    return dict(name=marker, xyz=end['xyz'], rot=[0, 0, 0], size=size, kind='contact', area=area,
                source=end['source'])


def routes(sites):
    contacts = [contact_box(*args) for args in CONTACTS]
    sites.update(league_contacts=contacts, gatekeeper={'xyz': GATE_XYZ, 'approach_xyz': GATE_APPROACH,
                                                      'source': 'main:0.2297 pc175,237'})
    anchors = {row['name']: row for row in du.inventory()['anchor_candidates']
               if row['name'] in ('mp_poke_league', 'mp_poke_league_rooftop')}

    def outdoor(name, yaw, *, height=0, method):
        row = anchors[name]
        xyz, _ = du.pose(row['scene'], row['node_path'])
        return ce.endpoint(vc.AREA, [xyz[0], xyz[1] + height, xyz[2]], math.radians(yaw),
                           offset=0, evidence=dict(name=name, scene=row['scene'], controller=method,
                                                   offset=[0, height, 0], fade_seconds=0.5))

    outside = outdoor('mp_poke_league', 45, method='champ_0270 / dyn:0.2491')
    sites['interview_failure'] = dict(outside, yaw=math.radians(-120))
    sites['roof_resume'] = outdoor('mp_poke_league_rooftop', 135, method='main:0.2297')
    return {
        'league-interview': [outside,
            named('a_pl02', 'pos_event_a_pl02_front_entrance', vc.INTERVIEW, yaw=90,
                  delta=(-3, 0, -.5), method='main:0.2297')],
        'league-battle': [
            named('a_pl02', 'pos_event_a_pl02_rear_entrance', vc.INTERVIEW, yaw=0, method='main:0.2299'),
            named('a_pl11', 'mp_a_pl11_front_entrance', vc.CHAMBER, yaw=180, method='main:0.2299')],
        'league-roof': [
            named('a_pl11', 'mp_a_pl11_rear_entrance', vc.CHAMBER, yaw=0, method='main:0.2301 cancel'),
            outdoor('mp_poke_league_rooftop', 135, height=6.3, method='main:0.2301')],
    }


def extra_actors(sites):
    from W6T_trainers import tile_of

    xyz = sites['gatekeeper']['xyz']
    return [dict(name=STAFF[0], pack=STAFF[2], ids={'npc': locale.GATEKEEPER}, area=vc.AREA,
                 za_xyz=xyz, za_rot=[0, math.pi/4, 0], tile=tile_of(xyz[0], xyz[2]),
                 spawner='spawner_pld_vcl_00000007', requires=[], progress=None, trader=True)]


def table_builder(files, actors, variants, routes, sites):
    import VC_interview as prior
    import W6C_build as b
    import W6C_trigger as trigger
    import W25b_tests as boxes
    from VC2_fades import patch
    from W25C_menu import EVENT, HOST, key
    from W25_glaseado import REG
    from W25_gym_tests import branch, off, on

    def script(_):
        return locale.commands(routes, sites)

    out = prior.table_builder(files, actors, variants, routes, sites, script=script,
                              geeta_return=locale.transition(routes['league-interview'][0], same_area=True))
    out[EVENT] = patch(out[EVENT])
    for area in (vc.INTERVIEW, vc.CHAMBER):
        out[REG] = boxes.position_boxes(out[REG], [row for row in sites['league_contacts'] if row['area'] == area],
                                        area=area)
    halt = {'code': 61, 'params': ['0', '0', '-1', '180']}
    warn = lambda label: locale.say(label, speaker='')  # The source stoppers are system messages.
    roof = {'code': 22, 'params': [HOST, key('vc2_roof')]}
    room_branches = (
        [branch([], *warn('champ_0200_stopper_01'), halt)],
        [branch([on(vc.INTERVIEW_PASSED)], *locale.transition(routes['league-battle'][1])),
         branch([], *locale.say('champ_0180_stopper_01'), halt)],
        [branch([], *warn('champ_0220_stopper_01'), halt)],
        [branch([on(vc.ELITE_CLEAR), off(vc.CHAMPION)], roof),
         branch([], *warn('champ_0220_stopper_02'), locale.move(routes['league-roof'][0]))],
    )
    out[b.MAP_TRIGGER] = trigger.append(out[b.MAP_TRIGGER], [
        dict(kind=5, params=[row['name']], branches=branches)
        for row, branches in zip(sites['league_contacts'], room_branches, strict=True)
    ])
    return out


def mount(packaged, root, *, registry):
    vc.mount(packaged, root, registry=registry, profile=sys.modules[__name__])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('packs', 'stage', 'check'))
    cli.add_argument('--packs', required=True, type=Path)
    cli.add_argument('--output', type=Path, default=vc.uu.PRIVATE / 'chatgpt/VC/w21-stock' / STAGE)
    cli.add_argument('--items', type=Path)
    cli.add_argument('--moves', type=Path)
    args = cli.parse_args()
    if args.action == 'packs':
        vc.build_packs(args.packs, (STAFF,))
    elif args.items and args.moves:
        vc.stage(args.output, args.packs, args.items, args.moves, check=args.action == 'check',
                 profile=sys.modules[__name__])
    else:
        cli.error('stage and check require --items and --moves')


if __name__ == '__main__':
    main()
