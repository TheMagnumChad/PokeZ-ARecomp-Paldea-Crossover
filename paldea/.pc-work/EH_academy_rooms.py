"""Private Academy room checkpoints and the DY front-door replay layer."""
import argparse
import re
from pathlib import Path

import DU_interiors as du
import DY_mesagoza as dy
from DU_interiors import ce, source
from EA_area_zero_rooms import replace_private
from DN_terarium import long_path

BASE = source.SV_SOURCE.workspace(ce.PRIVATE / 'chatgpt/EH') / 'rooms-01'
HALL = 'a_sch_entrance01'
LABEL = 'eh-academy-return-a01'


def rooms():
    names = sorted(r for r in du.inventory()['room_labels'] if re.fullmatch(r'a_sch_[a-z]+[0-9]+[a-z]?', r))
    return {r: ce.ACADEMY if r == HALL else f'p1_eh{i:02}' for i, r in enumerate(names)}


def markers(room):
    path = du.event_path(room)
    return [name for obj in du.parsed(path)['objects']
            if (name := du.towns.root_name(obj)).startswith('pos_event_map_change_')]


def pairs():
    # SV uses a room selection menu. Assign distinct physical hall portals for the port.
    areas = rooms()
    portals = sorted(markers(HALL))
    destinations = sorted(areas.keys() - {HALL})
    if len(portals) < len(destinations):
        raise ValueError('Insufficient distinct hall portals')
    return {room: (du.named(ce.ACADEMY, du.event_path(HALL), portal),
                   du.named(areas[room], du.event_path(room), markers(room)[0],
                            offset=1 if room.startswith("a_sch_dorm") else 2))
            for room, portal in zip(destinations, portals)}


def stage():
    routes = pairs()
    contacts = du.stage_doors(routes, folder=BASE / 'contacts', prefix='eh_door')
    reports = {}
    for room, area in rooms().items():
        folder = BASE / area
        ends = ([ce.source_routes()[0]["academy"][1], *[p[0] for p in routes.values()]]
                if room == HALL else [routes[room][1]])
        if not folder.exists():
            files, report = du.room_files(room, ends, {}, area=area)
            du.publish(folder, files, dict(report, endpoints=ends))
        reports[area] = du.checked_files(folder)
    manifest = ce.read_json(ce.LEGACY_BASE / 'manifest.json')
    registry = manifest['registry_file']
    reports.pop(ce.ACADEMY)
    files = {registry.split('/romfs/')[1]: du.room_registry((dy.STAGE / registry).read_bytes(), reports)}
    path = ce.leaf_path(ce.ACADEMY)
    old = du.scene.parse((ce.LEGACY_BASE / ce.MOD / path).read_bytes())['objects']
    extra = du.scene.parse(ce.verified(BASE / 'contacts/romfs' / path, contacts['files'][path]))['objects']
    ce.put_scene(files, path, ce.leaf(old + extra))
    if not (BASE / 'overlay').exists():
        du.publish(BASE / 'overlay', files, {})
    published = du.checked_files(BASE / 'overlay')['files']
    if {p: ce.digest(b) for p,b in files.items()} != {p:r['sha256'] for p,r in published.items()}:
        raise ValueError('Changed Academy overlay')


def mount(value, data):
    from za_w4_area_layer import route
    if value != BASE.name:
        raise ValueError('Unknown EH stage')
    dy.mount({'release': dy.STAGE.name}, data)
    manifest = ce.read_json(ce.LEGACY_BASE / 'manifest.json')
    chunks = [BASE / a for a in rooms().values()] + [BASE / 'contacts', BASE / 'overlay']
    hall = set(ce.aliases(ce.leaf_path(ce.ACADEMY)))
    registry = manifest['registry_file']
    for chunk in chunks:
        for p, row in du.checked_files(chunk)['files'].items():
            if chunk.name == 'contacts' and p in hall:
                continue
            rel = registry if registry.endswith('/romfs/' + p) else ce.MOD + p
            target = long_path(Path(data) / rel)
            if target.exists():
                before = ce.digest(target.read_bytes())
                if before == row['sha256']:
                    continue
                prior = dy.STAGE / rel
                if not prior.exists():
                    prior = ce.LEGACY_BASE / rel
                if chunk.name not in ('overlay', ce.ACADEMY) or not prior.exists() or before != ce.digest(prior.read_bytes()):
                    raise ValueError(f'Layer conflict at {p}')
            target.parent.mkdir(parents=True, exist_ok=True)
            replace_private(target, ce.verified(chunk / 'romfs' / p, row))
    exterior = ce.source_routes()[0]['academy'][0]
    for p, body in route(ce.CITY, exterior['arrival_xyz']).items():
        replace_private(long_path(Path(data) / ce.MOD / p), body)
    return {'stage': BASE.name, 'area': ce.CITY}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['--check', 'stage', 'run'], nargs='?')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('plan', nargs='?', type=Path)
    from world_source_args import world_args
    args = parser.parse_args(world_args())
    if args.check:
        from EH_fixture import check
        check()
    elif args.action == 'stage':
        stage()
    elif args.action == 'run' and ce.read_json(args.plan)['label'] == LABEL:
        import run_unified_za_qa as qa
        qa.LAYERS['eh_ingredient'] = 'EH_academy_rooms'
        raise SystemExit(qa.main(args.plan))
