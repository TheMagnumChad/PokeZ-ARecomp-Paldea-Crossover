"""Build nine Area Zero rooms from the selected SV copy. Only 'run' starts the lead's QA."""
import argparse
import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import DU_interiors as du
from DU_interiors import ce, scene, source
import W4Z_area_zero as crater

PRIVATE = source.SV_SOURCE.workspace(ce.PRIVATE / 'chatgpt/EA')
ROOMS = {'a_w23_' + code: 'p1_e' + code for code in
         ('i11', 'i12', 'i13', 'i14', 'i21', 'i22', 'i23', 'd10', 'd11')}
BASE = PRIVATE / 'doors-04'
CONTACTS = PRIVATE / 'grounded-contacts-04'
LABEL = 'ea-rs1-return-a01'
FIELD = ce.AREA_ZERO


def door_pairs():
    rows = du.inventory()['transitions']
    pairs = {}

    def from_sheet(row, area, incoming):
        xyz, yaw = du.pose(row['scene'], row['node_path'])
        offset = incoming['destOffset']
        if math.dist(xyz, row['source_xyz']) > .01 or offset['x'] or offset['y']:
            raise ValueError(f'Unexpected door placement at {row["name"]}')
        return ce.endpoint(area, xyz, yaw, offset=offset['z'],
                           evidence={'scene': row['scene'], 'name': row['name']})

    def add_pair(left, right, lhs_area):
        a, = [r for r in rows if r['source_zone'] == left and
              r['property_sheet'].get('mapChangeInfo', {}).get('destScene') == right + '_event']
        ab = a['property_sheet']['mapChangeInfo']
        b, = [r for r in rows if r['source_zone'] == right and r['name'] == ab['destLocation'] and
              r['property_sheet'].get('mapChangeInfo', {}).get('destLocation') == a['name']]
        ba = b['property_sheet']['mapChangeInfo']
        if ba['destScene'].removesuffix('_event') != left:
            raise ValueError(f'Broken SV return from {right}')
        pairs[right] = [from_sheet(a, lhs_area, ba), from_sheet(b, ROOMS[right], ab)]

    for room in list(ROOMS)[:5]:
        add_pair('a_w23_field', room, FIELD)
    add_pair('a_w23_d10', 'a_w23_d11', ROOMS['a_w23_d10'])
    # SV scripts operate the elevator. Give its three destinations distinct physical
    # contacts around the source cabin's central warp point, all facing the clear floor.
    cabin = 'a_w23_i22'
    center = du.named(ROOMS[cabin], du.event_path(cabin), 'event_warp_point')
    for room, angle in [('a_w23_i21', 0), ('a_w23_i23', 2*math.pi/3), ('a_w23_d10', -2*math.pi/3)]:
        yaw = center['yaw'] + angle
        side = ce.endpoint(ROOMS[cabin], ce.offset_xyz(center['xyz'], yaw, 2.2),
                           yaw + math.pi, offset=1.6, evidence={**center['source'], 'cabin_offset': 2.2})
        landing = du.named(ROOMS[room], du.event_path(room), 'event_elevator_point', offset=2)
        pairs['lift-' + room] = [landing, side]
    return pairs


def local_lights(room, files):
    _, paths = du.render_roots(room)
    roots = []
    refs = set()
    for path in paths:
        for obj in du.parsed(path)['objects']:
            lights = [c for c in obj['children'] if c['type'] == 'trinity_LightApplierComponent']
            if lights:
                if obj['type'] != 'trinity_SceneObject':
                    raise ValueError(f'Unexpected light parent in {room}')
                roots.append(dict(obj, children=lights))
                refs.update(p for light in lights for p in du.towns._strings(light) if p.endswith('.trlgt'))
    if roots:
        assets, missing = source.closure(sorted(refs))
        if missing or len(refs) < 1:
            raise ValueError(f'Unresolved local lights in {room}: {missing}')
        for p, (_, b) in assets.items():
            if files.setdefault(p, b) != b:
                raise ValueError(f'Conflicting light bytes at {p}')
        logical = ce.root_path(ROOMS[room])
        main = scene.parse(files[logical])
        main['objects'].extend(roots)
        ce.put_scene(files, logical, ce.encode_scene(main))
    return sorted(refs)


def chunks():
    return [PRIVATE / 'rooms-01' / area for area in ROOMS.values()] + [CONTACTS]


def exterior_support(pairs):
    import numpy as np
    from W4C_ground_models import local_triangles
    from W4_collider_convert import chain_matrix
    ends = {k: a for k, (a, _) in pairs.items() if a['area'] == FIELD}
    points = {k + suffix: end[key] for k, end in ends.items()
              for suffix, key in [('-contact', 'xyz'), ('-return', 'arrival_xyz')]}
    x, y, z = ends['a_w23_i11']['xyz']
    points['replay'] = [x, y, z-1.65]
    floors = {}
    roots, _, _ = crater.census_roots()
    for root in roots:
        if root['part'] not in ('azg', 'azs'):
            continue
        for path, chain, _ in root['colliders']:
            tris, mode = local_triangles([path])[path]
            if mode != 'decoded' or not len(tris):
                continue
            m = np.asarray(chain_matrix(chain))
            world = tris @ m[:3,:3].T + m[:3,3]
            low, high = world.min(axis=1), world.max(axis=1)
            for key, (x,y,z) in points.items():
                hits = (low[:,0]<=x) & (x<=high[:,0]) & (low[:,2]<=z) & (z<=high[:,2])
                h = crater.surface_y(world[hits], x, z, y+1)
                if h is not None and (key not in floors or h > floors[key]['height']):
                    floors[key] = dict(height=round(float(h), 5), collider=path)
    for key, (_,y,_) in points.items():
        if key not in floors or abs(y - floors[key]['height']) > 2:
            raise ValueError(f'No W4Z supporting floor near {key}')
    for k, end in ends.items():
        end['source']['sv_xyz'] = end['xyz']
        end['xyz'] = list(end['xyz'])
        end['xyz'][1] = floors[k+'-contact']['height'] + .08
        end['arrival_xyz'][1] = floors[k+'-return']['height'] + .08
        end['exit_height'] = end['arrival_xyz'][1] - end['xyz'][1]
    points['replay'][1] = round(floors['replay']['height'] + .45, 5)
    return dict(floors=floors, replay=points['replay'])


def prepare():
    pairs = door_pairs()
    reports = {}
    for room, area in ROOMS.items():
        ends = [e for pair in pairs.values() for e in pair if e['area'] == area]
        folder = PRIVATE / 'rooms-01' / area
        meta = json.loads(json.dumps(dict(room=room, area=area, endpoints=ends,
                                         sv_identity=source.SV_SOURCE.identity())))
        if not folder.exists():
            files, report = du.room_files(room, ends, {}, area=area)
            report['local_lights'] = local_lights(room, files)
            du.publish(folder, files, {**report, **meta})
        report = du.checked_files(folder)
        if any(report[k] != v for k,v in meta.items()) or report['light_selectors'] != du.light_rows()[room]:
            raise ValueError(f'Incompatible room checkpoint for {room}')
        reports[area] = report
        print(room, report['collider_window'], flush=True)
    support = exterior_support(pairs)
    contacts = du.stage_doors(pairs, folder=CONTACTS, prefix='ea_door')
    return reports, contacts, support


def inherited():
    da, files = ce.checked_stage(ce.BASE)
    root, world = ce.read_area_zero(da)
    records = {r['id']: r for r in world['warp_records']['records']}
    expected = ce.read_json(du.HERE / 'W4Z_warp_records.json')['records']
    for record in expected:
        if record['id'] in ('research-stations','zero-lab') and records[record['id']]['from'] != record['from']:
            raise ValueError('W4Z station or lab stub changed')
    return da, files, root, world


def stage():
    reports, contacts, support = prepare()
    da, files, root, world = inherited()
    parent = ce.leaf_path(FIELD)
    before = files[ce.MOD + parent]
    landing, = scene.parse(before)['objects']
    if ce.objects.name(landing) != 'w4z_az_land01':
        raise ValueError('Expected the DA Zero Gate return contact')
    assets = du.combined_assets(chunks())
    merged = ce.leaf([landing, *scene.parse(ce.verified(assets[parent][1], assets[parent][0]))['objects']])
    additions = {}
    ce.put_scene(additions, parent, merged)
    registry = da['registry_file']
    reg_key = registry.split('/romfs/', 1)[1]
    additions[reg_key] = du.room_registry(files[registry], reports)
    occupied = {row['logical_path']: row['sha256'] for row in world['files']}
    for p in occupied.keys() & assets.keys():
        if assets[p][0]['sha256'] != occupied[p]:
            raise ValueError(f'Room conflicts with W4Z at {p}')
    if overlap := source.za_overlap(list(assets)):
        raise ValueError(f'Room paths overlap stock Z-A: {overlap[:3]}')
    meta = dict(stage=BASE.name, da_sha256=ce.digest((ce.BASE/'manifest.json').read_bytes()),
                w4z_sha256=ce.digest((root/'overlay-manifest.json').read_bytes()),
                chunks={p.relative_to(PRIVATE).as_posix(): ce.digest((p/'manifest.json').read_bytes()) for p in chunks()},
                registry=registry, exterior_contacts=len(contacts['doors'][FIELD])+1, exterior_support=support,
                before={reg_key: ce.digest(files[registry]), **{p: ce.digest(files[ce.MOD+p]) for p in ce.aliases(parent)}})
    if not BASE.exists():
        du.publish(BASE, additions, meta)
    result = du.checked_files(BASE)
    if any(result[k] != v for k,v in meta.items()) or any(result['files'][p]['sha256'] != ce.digest(b) for p,b in additions.items()):
        raise ValueError('EA sealed composition no longer matches its inputs')
    return result


def replace_private(target, body):
    with TemporaryDirectory(dir=target.parent) as tmp:
        new = Path(tmp)/'new'
        new.write_bytes(body)
        os.replace(new, target)


def mount(value, data):
    from CI_mesagoza_stage import long_path
    from za_w4_area_layer import route
    data = Path(data).resolve(strict=True)
    if data != ce.PRIVATE/'unified-za-qa'/LABEL/'data' or value['stage'] != BASE.name or value['area'] != FIELD:
        raise ValueError('EA requires its fresh private Station 1 QA copy')
    report = du.checked_files(BASE)
    if value['travel_position'] != report['exterior_support']['replay']:
        raise ValueError('Replay position differs from the sampled Station 1 approach')
    da, _, root, _ = inherited()
    if (ce.digest((ce.BASE/'manifest.json').read_bytes()) != report['da_sha256'] or
            ce.digest((root/'overlay-manifest.json').read_bytes()) != report['w4z_sha256'] or
            report['chunks'] != {p.relative_to(PRIVATE).as_posix(): ce.digest((p/'manifest.json').read_bytes()) for p in chunks()}):
        raise ValueError('EA stage dependencies changed')
    assets = du.combined_assets(chunks())
    state = ce.mount(dict(area_zero=True, terrain_proof=False, travel_position=da['zero_gate_start']), data)
    for path, (row, src) in assets.items():
        if path in report['before']:
            continue
        target = long_path(data / ce.MOD / path)
        if target.exists():
            ce.verified(target, row)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            if path.endswith('.trscn'):
                target.write_bytes(ce.verified(src, row))
            else:
                os.link(src, target)
    for p, old in report['before'].items():
        rel = report['registry'] if report['registry'].endswith('/romfs/'+p) else ce.MOD+p
        target = long_path(data / rel)
        if ce.digest(target.read_bytes()) != old:
            raise ValueError(f'Unexpected DA mount at {p}')
        replace_private(target, ce.verified(BASE/'romfs'/p, report['files'][p]))
    travel = route(ce.WORLD, da['zero_gate_start'])
    for p, body in route(FIELD, value['travel_position']).items():
        target = long_path(data / ce.MOD / p)
        if target.read_bytes() != travel[p]:
            raise ValueError('Private DA travel tables changed')
        if travel[p] != body:
            replace_private(target, body)
    return dict(stage=BASE.name, rooms=len(ROOMS), da=state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['rooms','stage','run'])
    parser.add_argument('plan', nargs='?', type=Path)
    from world_source_args import world_args
    args = parser.parse_args(world_args())
    if args.action == 'run':
        plan = ce.read_json(args.plan)
        if plan['label'] != LABEL or plan['supplied_save_seed'] != 'lumiose-open-01':
            raise ValueError('Unexpected EA replay control')
        inherited()
        du.checked_files(BASE)
        import run_unified_za_qa as qa
        qa.LAYERS['ea_ingredient'] = 'EA_area_zero_rooms'
        return qa.main(args.plan)
    if args.action == 'rooms':
        prepare()
    else:
        stage()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
