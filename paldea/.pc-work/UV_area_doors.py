"""Violet Area Zero threshold staging, including mutually exclusive Zero Lab leaves."""
import argparse

import EA_area_zero_rooms as ea
import UM_rooms
from UF_doors import ce, du, endpoints, info, oy

STAGE = du.source.SV_SOURCE.workspace(oy.PRIVATE) / 'uv-area-doors-01'
PROGRESSION = STAGE.with_name('uv-area-progression-01')
GATES = {'a_w23_i01': 'p1_uvg1', 'a_w23_i02': 'p1_uvg2'}
FIELD = ce.AREA_ZERO
WORLD = oy.WORLD
LABS = {'a_w23_i21': 'locked', 'a_w23_i21_2': 'unlocked'}
SWITCH_FLAG = 'FSYS_YMAP_SCENARIO_SDC02_0250'
DLC_STOPPER_FLAG = 'FSYS_YMAP_SCENARIO_SDC02_0254'


def select_lab(flags):
    cleared = flags[SWITCH_FLAG]
    if type(cleared) is not bool:
        raise ValueError('Zero Lab requires the Violet sdc02_0250 progression state')
    return 'unlocked' if cleared else 'locked'


def end(row, incoming, area):
    xyz, yaw = du.pose(row['scene'], row['node_path'])
    delta = info(incoming)['destOffset']
    if abs(delta['x']) > .001:
        raise ValueError(f'Unsupported lateral door offset at {row["name"]}')
    result = ce.endpoint(area, xyz, yaw, offset=delta['z'],
                         evidence={'scene': row['scene'], 'name': row['name']})
    result['exit_height'] = delta['y']
    result['arrival_xyz'][1] += delta['y']
    return result


def named(room, name, *, offset=2):
    return du.named(GATES[room], du.event_path(room), name, offset=offset)


def plan():
    upper, lower = GATES
    gate = endpoints()[0]
    outside, inside = next(pair for pair in gate if pair[1]['source_zone'] == upper)
    pairs = {'zero-gate': (end(outside, inside, WORLD), end(inside, outside, GATES[upper]))}
    # The two elevator anchors live in distinct Violet scene roots.
    pairs['gate-elevator'] = (named(upper, 'event_elevator_point'),
                              named(lower, 'event_elevator_point'))
    record = ce.read_json(du.HERE / 'W4Z_warp_records.json')['landing']
    landing = ce.endpoint(FIELD, record['arrival_xyz'], record['yaw'], offset=0,
                          evidence={'key': 'w4z_az_land01', 'name': record['point']})
    pairs['area-zero-descent'] = (named(lower, 'event_pos_warp_to_atlantis'), landing)
    stoppers = {}
    for outer, inner in gate:
        room = inner['source_zone']
        if room not in LABS and room not in tuple(ea.ROOMS)[:4]:
            continue
        area = ea.ROOMS[room] if room in ea.ROOMS else UM_rooms.targets()[room][0]
        pairs[room] = (end(outer, inner, FIELD), end(inner, outer, area))
        if room in LABS:
            data = info(outer)
            stoppers[LABS[room]] = {'route': room, 'source_group': outer['scene'],
                                   'marker': data['stopperId'], 'event': data['stopperFlag']}
    if len(pairs) != 9 or set(stoppers) != set(LABS.values()):
        raise ValueError('Violet Area Zero thresholds changed')
    return pairs, stoppers


def build():
    pairs, stoppers = plan()
    files = {}
    donor = oy.door_donor()
    rooms = {}
    inner = {**GATES, **{room: ea.ROOMS[room] for room in tuple(ea.ROOMS)[:5]},
             'a_w23_i21_2': pairs['a_w23_i21_2'][1]['area']}
    for room, area in inner.items():
        ends = [endpoint for pair in pairs.values() for endpoint in pair if endpoint['area'] == area]
        if room in GATES:
            members, _ = du.room_files(room, ends, {}, area=area,
                                       light_loader=lambda name: du.lighting(name, extra_probes=True))
            hashes = {name: ce.digest(body) for name, body in members.items()}
        else:
            checkpoint = ((UM_rooms.STAGE if room.endswith('_2') else ea.PRIVATE / 'rooms-01') / area)
            report = du.checked_files(checkpoint)
            if report['room'] != room:
                raise ValueError(f'Unrelated Area Zero room checkpoint: {room}')
            members = {name: ce.verified(oy.long(checkpoint / 'romfs' / name), row)
                       for name, row in report['files'].items() if name not in ce.aliases(ce.leaf_path(area))}
            hashes = {name: report['files'][name]['sha256'] for name in members}
        rooms[area] = {'source': room, 'arrival': ends[0]['arrival_xyz'], 'lights': du.light_rows()[room]}
        for name, body in members.items():
            if name in files and ce.digest(files[name]) != hashes[name]:
                raise ValueError(f'Area Zero room overlap: {name}')
            files[name] = body
    shared = {route: pair for route, pair in pairs.items() if route not in LABS}
    records = ce.record_doors(shared, donor, prefix='uv_az')
    for area, rows in records.items():
        ce.put_scene(files, ce.leaf_path(area), ce.leaf([r['object'] for r in rows]))
    for room, variant in LABS.items():
        lab = ce.record_doors({room: pairs[room]}, donor, prefix=f'uv_{variant}_')
        outside, = lab[FIELD]
        area = pairs[room][1]['area']
        inside, = lab[area]
        ce.put_scene(files, ce.leaf_path(area), ce.leaf([inside['object']]))
        stoppers[variant]['name'] = outside['key']
        # The active story state needs exactly one contact at the almost coincident lab threshold.
        files[f'uv-variants/{variant}.trscn'] = ce.leaf([r['object'] for r in records[FIELD]] + [outside['object']])
    return files, dict(kind='uv_area_doors', rooms=rooms, lab_variants=stoppers, routes=pairs,
                       source=du.source.SV_SOURCE.identity(), native_verified=False)


def check():
    receipt = du.checked_files(STAGE)
    pairs, stoppers = plan()
    claims = receipt['lab_variants']
    if (ce.json_bytes(receipt['routes']) != ce.json_bytes(pairs) or set(claims) != set(stoppers)
            or any(any(claims[state][key] != val for key, val in row.items())
                   for state, row in stoppers.items())):
        raise ValueError('The Area Zero route stage changed')
    root = STAGE / 'romfs'
    shared = (root / ce.leaf_path(FIELD)).read_bytes()
    objects = ce.scene.parse(shared)['objects']
    for state, row in claims.items():
        candidate = (root / f'uv-variants/{state}.trscn').read_bytes()
        nodes = ce.scene.parse(candidate)['objects']
        if nodes[:-1] != objects or ce.objects.name(nodes[-1]) != row['name']:
            raise ValueError(f'Zero Lab {state} is not an exclusive addition to the shared leaf')
        blob = ce.door_blob(nodes[-1], 'trinity_GluePlugin')['payload']
        peer, area = [ce.scene._str(blob, ce.scene._ref(blob, field)) for field in ce.door_link_fields(blob)]
        expected = receipt['routes'][row['route']][1]['area']
        if area != expected or [ce.objects.name(o) for o in ce.scene.parse(
                (root / ce.leaf_path(expected)).read_bytes())['objects']] != [peer]:
            raise ValueError(f'Zero Lab {state} has no reciprocal contact')
    return receipt


def progression(receipt, stage):
    from UF_replay import write_once

    states = {}
    for cleared in (False, True):
        variant = select_lab({SWITCH_FLAG: cleared})
        route = receipt['lab_variants'][variant]
        leaf = f'uv-variants/{variant}.trscn'
        states[variant] = dict(group_switch_completed=cleared, rule=route, leaf=leaf,
                               sha256=receipt['files'][leaf]['sha256'])
    payload = ce.json_bytes(dict(
        area=FIELD, switch_flag=SWITCH_FLAG, switch_event='sdc02_0250',
        switch_evidence=['dyn:0.1196', 'main:0.1935'], unlocked_stopper_flag=DLC_STOPPER_FLAG,
        states=states, native_enabled=False))
    manifest = ce.json_bytes(dict(kind='uv_area_progression',
                                 files={'zero-lab.json': dict(size=len(payload), sha256=ce.digest(payload))}))
    files = {'zero-lab.json': payload, 'manifest.json': manifest}
    if stage:
        PROGRESSION.mkdir(parents=True, exist_ok=True)
        for name, body in files.items():
            write_once(PROGRESSION / name, body)
    if any((PROGRESSION / name).read_bytes() != body for name, body in files.items()):
        raise ValueError('Changed Zero Lab progression plan')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'check'))
    args = parser.parse_args()
    if args.mode == 'stage' and not STAGE.exists():
        files, report = build()
        du.publish(STAGE, files, report)
    receipt = check()
    progression(receipt, args.mode == 'stage')
    print(f'{len(receipt["routes"])} routes, {len(receipt["rooms"])} rooms')


if __name__ == '__main__':
    main()
