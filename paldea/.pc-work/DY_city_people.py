"""Mesagoza's resident cast and storefronts, read from the local SV scenes."""
import math

import DU_interiors as du
import DT_town_npcs as dt
import CE_transitions as ce

CITY = ce.CITY
RELEASE = 'dt-mesagoza-city-a02'
ROOMS = {'a_c01_hairsalon': 'p1_dyhs', **{
    f'a_c01_sandwich{i:02}': f'p1_dys{i}' for i in (1, 2, 3, 5, 6)}}


def residents():
    from DY_city_scene import sources
    catalog = du.inventory()['scenes']
    path, = [v['stored'] for p, v in catalog.items() if p.endswith('/c01_npc.trscn')]
    out = []
    for scene in [path, *sources()]:
        for i, node in enumerate(du.parsed(scene)['objects']):
            for r in dt.humans(node):
                key = dt.digest(f"{CITY}/{scene}/{i}/{r['node']}".encode())[:13]
                out.append(dict(r, name=du.towns.root_name(node), scene=scene, ordinal=i, area=CITY,
                                town='c01', id='npc_dt_'+key, spawner='spawner_dt_'+key))
    if not out or len({r['id'] for r in out}) != len(out):
        raise ValueError('Invalid Mesagoza resident census')
    return out


def stage_people():
    import json
    rows = residents()
    root = dt.release_dir(RELEASE)
    if not root.exists():
        mapped, missing, _ = dt.resolve(rows)
        if missing:
            raise ValueError(f"{len(missing)} Mesagoza appearances unresolved: {missing[0]['reason']}")
        dt.stage(RELEASE, rows, {CITY: ['c01']})
    manifest = dt.check(RELEASE)
    placed = json.loads(dt.checked(root, 'placements.json', manifest['placements']))
    if [{k: p[k] for k in r} for p, r in zip(placed, rows, strict=True)] != json.loads(json.dumps(rows)):
        raise ValueError('Sealed DT city placements differ from current SV sources')
    return manifest


def shops():
    rows = du.inventory()['transitions']
    pairs, stubs = {}, []
    for r in rows:
        info = r['property_sheet'].get('mapChangeInfo', {})
        if r['frame'] != 'mesagoza':
            continue
        if info.get('shopId') and not info.get('destScene'):
            xyz, yaw = du.pose(r['scene'], r['node_path'])
            if math.dist(xyz, r['source_xyz']) > .01:
                raise ValueError(f"Storefront moved: {r['name']}")
            stubs.append(dict(name=r['name'], scene=r['scene'], xyz=xyz, yaw=yaw, shop_id=info['shopId']))
            continue
        room = info.get('destScene', '').removesuffix('_event')
        if room not in ROOMS:
            continue
        inside, = [x for x in rows if x['source_zone'] == room and x['name'] == info['destLocation']
                   and x['property_sheet']['mapChangeInfo']['destLocation'] == r['name']]
        back = inside['property_sheet']['mapChangeInfo']
        # Rooms 05 and 06 name section 02 on return. Their unique, named peer is in section 01.
        if sum(x['frame'] == 'mesagoza' and x['name'] == back['destLocation'] for x in rows) != 1:
            raise ValueError('Ambiguous city return contact')
        ends = []
        for door, area, arrival in ((r, CITY, back), (inside, ROOMS[room], info)):
            xyz, yaw = du.pose(door['scene'], door['node_path'])
            delta = arrival['destOffset']
            if math.dist(xyz, door['source_xyz']) > .01 or abs(delta['x']) + abs(delta['y']) > .01:
                raise ValueError(f"Unexpected shop door pose: {door['name']}")
            ends.append(ce.endpoint(area, xyz, yaw, offset=delta['z'],
                                    evidence={'scene': door['scene'], 'name': door['name']}))
        if room in pairs:
            raise ValueError(f'Duplicate exterior for {room}')
        pairs[room] = ends
    if pairs.keys() != ROOMS.keys() or not stubs:
        raise ValueError('Incomplete city shop census')
    return pairs, stubs


def shop_layers(base):
    import json
    from W4_streaming_tree import ZA, resolve, _Budget
    from za_academy_area_registry import original_registry
    pairs, stubs = shops()
    reports = {}
    for room, area in ROOMS.items():
        folder = base / area
        ends = [pairs[room][1]]
        if not folder.exists():
            files, report = du.room_files(room, ends, {}, area=area)
            du.publish(folder, files, dict(report, room=room, endpoints=ends))
        reports[area] = du.checked_files(folder)
        if reports[area]['room'] != room or reports[area]['endpoints'] != json.loads(json.dumps(ends)):
            raise ValueError('Unexpected shop room')
    donor = ce.floor_donor()
    files, starts = {}, {}
    for i, shop in enumerate(stubs):
        area = f'p1_dm{i:02}'
        path, body, obj = ce.floor(donor, area, (0, 0, 0), (5, 5))
        files[path] = body
        empty = dict(label=area, default=du.scene.DEFAULT, flag=1, deps=[], objects=[])
        ce.put_scene(files, ce.root_path(area), ce.add_leaf(ce.encode_scene(empty), area, [obj]))
        inside = ce.endpoint(area, (0, .1, -2), 0)
        starts[area] = inside['arrival_xyz']
        pairs[shop['name']] = [ce.endpoint(CITY, shop['xyz'], shop['yaw'], evidence=shop), inside]
    source = f'{ce.AREA}/{ce.DOOR}'
    raw = resolve(ZA, [source], _Budget())[source]
    if ce.digest(raw) != ce.DOOR_SHA:
        raise ValueError('CE door donor changed')
    door, = du.scene.parse(raw)['objects']
    doors = ce.record_doors(pairs, door, prefix='dy_door')
    manifest, old = ce.checked_stage(ce.LEGACY_BASE)
    for area, records in doors.items():
        objects = []
        if area == CITY:
            path = ce.MOD + ce.leaf_path(CITY)
            existing = manifest['doors'][CITY]
            objects = du.scene.parse(ce.materialize(existing, du.scene.parse(old[path])['objects'],
                                     {ce.STORY['common_0215']}, {r['route'] for r in existing}))['objects']
        leaf = ce.leaf(objects + [r['object'] for r in records])
        for r, o in zip(records, du.scene.parse(leaf)['objects'][len(objects):], strict=True):
            glue = ce.door_blob(o, 'trinity_GluePlugin')['payload']
            if [du.scene._str(glue, du.scene._ref(glue, f)) for f in ce.door_link_fields(glue)] != [r['peer'], r['destination']]:
                raise ValueError('Shop door lost its peer')
        ce.put_scene(files, ce.leaf_path(area), leaf)
    registry = du.room_registry(old[manifest['registry_file']], reports)
    _, reflection = original_registry()
    registry = ce.add_areas(registry, reflection, starts, keep_all=True)
    return files, registry, stubs, reports
