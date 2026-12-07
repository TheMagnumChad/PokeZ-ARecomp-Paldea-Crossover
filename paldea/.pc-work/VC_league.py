"""Stage the Violet Champion Assessment and final Nemona battle on private D:."""
import argparse
from collections import defaultdict
from copy import deepcopy
import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import SL_encounters as sl
import UU_league as uu
from DD_progress_flags import BADGES, CHAMPION
from UF_doors import ce, du, oy

STAGE = 'league-02'
AREA = uu.AREA
INTERVIEW, CHAMBER = 'p1_dl02', 'p1_dl11'
ROOMS = {'a_pl02': INTERVIEW, 'a_pl11': CHAMBER}
ROUTES = {'league-interview': ('vc_entrance', 'vc_interview'),
          'league-battle': ('vc_interview_rear', 'vc_elite'),
          'league-roof': ('vc_elite_rear', 'vc_roof')}
INTERVIEW_PASSED = 'CROSSOVER_VC_INTERVIEW_PASSED'
INTERVIEW_FAILED = 'CROSSOVER_VC_INTERVIEW_FAILED'
FIRST_PASS = 'CROSSOVER_VC_INTERVIEW_FIRST_PASS'
NEMONA_WON = 'CROSSOVER_VC_NEMONA_WON'
MUSIC = ('CROSSOVER_VC_BGM_17', 'CROSSOVER_VC_BGM_18', 'CROSSOVER_VC_BGM_19')
ELITE_CLEAR = 'CROSSOVER_UU_HASSEL_WON'
ELITE_DOOR = 'CROSSOVER_VC_ELITE_DOOR_OPEN'
NEMONA = ('Nemona', 'rival_07', 'tr0040_friend-tr0040_00', 'sch_girl', 6)
INTERVIEW_NPC = 'npc_pld_vc_interview'
EXTRA_FLAGS = (INTERVIEW_FAILED, FIRST_PASS, *MUSIC)


def placements():
    from SZ_trials import placements as read
    from sv_source import fixture_or_selected

    source = fixture_or_selected()
    rows = {}
    for event, part, name in (
        ('0180', 'always', 'event_npc_champ_0180_ground'),
        ('0220', 'main', 'event_npc_champ_0220_ground'),
        ('0230', 'pre_start', 'pos_event_champ_0230'),
        ('0260', 'pre_start', 'event_npc_champ_0260_chairman'),
        ('0280', 'always', 'event_npc_champ_0280_rival'),
        ('0280', 'pre_start', 'pos_event_champ_0280'),
    ):
        rows.update(read(source, 'champ_' + event, part, [name]))
    return rows


def doors():
    pairs = du.door_pairs()[0]
    rooftop, = [row for row in du.inventory()['anchor_candidates']
                if row['name'] == 'mp_poke_league_rooftop']
    xyz, yaw = du.pose(rooftop['scene'], rooftop['node_path'])
    routes = {key: deepcopy(pairs[key]) for key in ('league-interview', 'league-battle')}
    routes['league-roof'] = [
        du.named(CHAMBER, du.event_path('a_pl11'), 'pos_event_a_pl11_rear_entrance', facing=0),
        ce.endpoint(AREA, xyz, yaw, offset=0, evidence={'name': rooftop['name'], 'scene': rooftop['scene']}),
    ]
    # Violet implements these transitions through the Champion scenario and League gate.
    for key, (source, target) in routes.items():
        source['source'].update(sv_transition={'league-interview': 'champ_0170',
                                               'league-battle': 'champ_0200',
                                               'league-roof': 'champ_0260'}[key])
        target['source'].update(sv_return='champ_0270' if key == 'league-roof' else 'champ_0180')
    return routes


def rooms(root, routes, sites, *, check, scripted=False):
    import FO_refcheck as fo
    import KN_rooms as kn

    cache = root.with_name(root.name + '-rooms')
    stock = fo.default_stock()
    metadata, members = {}, {}
    for room, area in ROOMS.items():
        arrivals = [pair[1] for pair in routes.values()] if scripted else [
            end for pair in routes.values() for end in pair
        ]
        if scripted:
            arrivals.append(routes['league-roof'][0])
        endpoints = [end for end in arrivals if end['area'] == area]
        folder = cache / area
        if not folder.exists() and not check:
            fixtures = {'rika': {'xyz': sites['event_npc_champ_0180_ground']['xyz'], 'area': INTERVIEW},
                        'court': {'xyz': sites['pos_event_champ_0230']['xyz'], 'area': CHAMBER}}
            files, audit = du.room_files(room, endpoints, fixtures, area=area)
            ce.put_scene(files, ce.leaf_path(area), ce.leaf([]))
            kn.finish_room(area, room, files, audit, [], stock, output=cache)
        report = du.checked_files(folder)
        if report['room'] != room:
            raise ValueError(f'VC expected {room} in {folder}')
        metadata[area] = dict(source=room, arrival=endpoints[0]['arrival_xyz'], lights=du.light_rows()[room])
        for logical, record in report['files'].items():
            source = folder / 'romfs' / logical
            if logical in members and sl.digest(members[logical].read_bytes()) != record['sha256']:
                raise ValueError(f'VC room member collision: {logical}')
            members[logical] = source
    if scripted:
        for area in (AREA, *ROOMS.values()):
            ce.put_scene(members, ce.leaf_path(area), ce.leaf([]))
    else:
        for area, rows in ce.record_doors(routes, oy.door_donor(), route_keys=ROUTES).items():
            ce.put_scene(members, ce.leaf_path(area), ce.leaf([row['object'] for row in rows]))
    return metadata, members


def cast(items, moves, sites):
    import DK_league as dk
    import W6T_trainers as w

    identity, forms, dependencies, elites = uu.entries(items, moves)
    court = sites['pos_event_champ_0230']['xyz']
    for idx, actor in enumerate(elites):
        if idx < 4:
            actor.update(area=CHAMBER, za_xyz=[court[0], court[1], court[2] - 3], za_rot=[0, 0, 0])
        else:
            site = sites['event_npc_champ_0260_chairman']
            actor.update(za_xyz=site['xyz'], za_rot=[0, site['yaw'], 0])
        actor['tile'] = w.tile_of(actor['za_xyz'][0], actor['za_xyz'][2])
        actor['requires'].append(INTERVIEW_PASSED)

    site = sites['event_npc_champ_0180_ground']
    interview = {key: elites[0][key] for key in ('name', 'pack')}
    interview.update(ids={'npc': INTERVIEW_NPC}, spawner='spawner_pld_vcl_00000005',
                     area=INTERVIEW, za_xyz=site['xyz'], za_rot=[0, math.pi, 0], tile='interview',
                     requires=list(BADGES), progress=None, trader=True)
    sv, za = w.read_sv(), w.read_za()
    admitted = dk.planned(identity)
    models, stock, _ = w.dlc_models()
    ctx = w.load_ctx(sv, za)
    ctx.update(w12_admit=admitted.apply(models), za_catalog_forms=stock, forms_only=True,
               w12_03b_models=admitted.models)
    item_map, active, _ = dk.cv.inputs(items, moves)
    dev_names = {value: name for name, value in za['enums']['DevID'].items()}
    name, role, pack, substitute, count = NEMONA
    variants = []
    site = sites['event_npc_champ_0280_rival']
    for work, starter in (('0', 'kusa'), ('1', 'hono'), ('2', 'mizu')):
        sv_id = f'{role}_{starter}'
        source = sv['trdata'][sv_id]
        cls = w.za_class(substitute, None)
        row = dk.variant(source, sv_id, cls, ctx, za, sv, active, item_map, {})
        ids = dict(trid=f'paldea_vc_nemo_{starter}', btl=f'btl_pld_vc_nemo_{starter}',
                   flag=NEMONA_WON, npc='npc_pld_vc_nemona')
        row['za_row']['trid'] = ids['trid']
        for i in range(1, 7):
            member = row['za_row'][f'poke{i}']
            member['devId'] = dev_names.get(member['devId'], member['devId'])
        if len(row['team']) != count or row['za_row']['aiDouble']:
            raise ValueError(f'VC did not retain the six singles slots: {sv_id}')
        row.update(ids=ids, name=name, pack=pack, area=AREA, za_xyz=site['xyz'],
                   za_rot=[0, site['yaw'], 0], tile=w.tile_of(site['xyz'][0], site['xyz'][2]),
                   spawner='spawner_pld_vcl_00000006', court='bae_pld_vc_nemona',
                   name_label=source['trNameLabel'], requires=[CHAMPION], progress=None,
                   starter_work=work, **{'class': cls})
        variants.append(row)
    return identity, forms, dependencies, [*elites, interview, variants[-1]], variants


def stage(root, packs, items, moves, *, check=False, profile=None):
    import W6T_trainers as w
    from VC_interview import text_files

    revision = profile.STAGE if profile else STAGE
    if root.resolve().drive.upper() != 'D:' or root.name != revision:
        raise ValueError('Expected a fresh private D: VC League stage')
    identity, forms, dependencies, actors, variants = cast(items, moves, sites := placements())
    routes = profile.routes(sites) if profile else doors()
    room_rows, files = rooms(root, routes, sites, check=check, scripted=bool(profile))
    if profile:
        actors.extend(profile.extra_actors(sites))
    assets = sl.animated_assets(actors, packs)
    records = {}
    for area in (AREA, INTERVIEW, CHAMBER):
        group = [row for row in actors if row['area'] == area]
        # The interviewer needs a physical spawner but no battle court.
        physical = [dict(row, court='bae_pld_vc_unused') if row.get('trader') else row for row in group]
        scenes, _ = w.scene_files(physical, area, namespace='vc')
        scenes = {p: raw for p, raw in scenes.items() if '/bae_pld_vc_unused_/' not in p}
        stem = f'{area}_vc_npc'
        records[area] = dict(area=area, sv_identity=identity, entries=group,
                             link=f'../{area}/sub_scene/{stem}_/{stem}.trscn',
                             members=sorted(scenes))
        files.update(scenes)
    files.update(assets)
    files.update(profile.text_files() if profile else text_files())
    doc = dict(kind='uf_door_stage', revision=revision, rooms=room_rows, routes=routes,
               door_gates={ROUTES['league-interview'][1]: list(BADGES),
                           ROUTES['league-battle'][1]: [INTERVIEW_PASSED],
                           ROUTES['league-roof'][1]: [ELITE_CLEAR]},
               encounters=records, variants=variants, forms=forms, dependencies=dependencies,
               sv_identity=identity, sites=sites, native_verified=False,
               files={name: {'sha256': sl.digest(body if isinstance(body, bytes) else body.read_bytes()),
                             'size': len(body) if isinstance(body, bytes) else body.stat().st_size}
                      for name, body in sorted(files.items())})
    if check or root.exists():
        if json.loads(ce.json_bytes(doc)) != json.loads((root / 'manifest.json').read_bytes()):
            raise ValueError(f'VC stage receipt differs: {root}')
        from UF_doors import staged

        staged(root)
    else:
        root.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='vc-', dir=root.parent) as scratch:
            pending = Path(scratch) / revision
            for logical, body in files.items():
                target = sl.long(pending / 'romfs' / logical)
                target.parent.mkdir(parents=True, exist_ok=True)
                if isinstance(body, bytes):
                    target.write_bytes(body)
                else:
                    os.link(body if str(body).startswith('\\\\?\\') else sl.long(body), target)
            (pending / 'manifest.json').write_bytes(ce.json_bytes(doc))
            du.checked_files(pending)
            pending.rename(root)
    links = '3 scripted transitions' if profile else '3 door pairs'
    print(f'{revision}: 2 rooms, {links}, 6 battles, 8 party variants, {len(files)} resources')


def build_packs(output, extra=()):
    # Same W24 conversion and validation as UU, in a separate cache.
    old = uu.CAST
    try:
        uu.CAST = (*old, NEMONA, *extra)
        uu.pack_stage(output)
    finally:
        uu.CAST = old


def mount_rooms(packaged, root, registry):
    from ST_open_preflight import check_vc
    from UF_doors import mount_rooms as mount

    check_vc(root)
    return mount(packaged, root, registry)


def mount(packaged, root, *, registry, profile=None):
    from VC_interview import table_builder
    from W25_glaseado import REG
    from W25b_tests import za_read

    doc = json.loads((root / 'manifest.json').read_bytes())
    records = [(root, {**row, 'files': {key: doc['files'][key] for key in row['members']}})
               for row in doc['encounters'].values()]
    build = profile.table_builder if profile else table_builder
    sl.mount(packaged, (), registry=registry, namespace='vc', records=records,
             table_builder=lambda files, actors, _: build(files, actors, doc['variants'],
                                                            doc['routes'], doc['sites']),
             extra_loaders={REG: za_read})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('packs', 'stage', 'check'))
    parser.add_argument('--packs', required=True, type=Path)
    parser.add_argument('--output', type=Path, default=uu.PRIVATE / 'chatgpt/VC/stock' / STAGE)
    parser.add_argument('--items', type=Path)
    parser.add_argument('--moves', type=Path)
    args = parser.parse_args()
    if args.action == 'packs':
        build_packs(args.packs)
    else:
        if not args.items or not args.moves:
            parser.error('stage and check require --items and --moves')
        stage(args.output, args.packs, args.items, args.moves, check=args.action == 'check')


if __name__ == '__main__':
    main()
