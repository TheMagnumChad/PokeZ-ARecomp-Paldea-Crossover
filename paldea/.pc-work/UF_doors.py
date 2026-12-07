"""Audit Violet doorway records and stage reciprocal links to existing imported rooms."""

import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import OY_door as oy
import DU_interiors as du
import DY_city_people as dy
from DU_interiors import ce, scene


STAGE = oy.PRIVATE / 'oy-doors-02'
KN = oy.PRIVATE / 'kn-03'
WORLD = oy.WORLD
ROOMS = {room: area for room, area in du.ROOMS.items() if room.startswith(('a_t', 'a_c', 'a_w'))}
ACADEMY = 'a_sch_entrance01'
HOUSE = 'a_t01_i01'
SLOT_NAMES = {'academy': ACADEMY, 'gym': 'a_t03_g01', 'shop': 'a_c01_sandwich01'}
QA_KEY = 'uf_ingredient'


def info(row):
    sheet = row['property_sheet']
    return sheet.get('mapChangeInfo', sheet)


def stem(path):
    return Path(path).stem.removesuffix('_0')


def endpoints():
    rows = du.inventory()['transitions']
    inside = [row for row in rows if row['frame'] == 'room']
    outside = [row for row in rows if row['frame'] != 'room']
    paired = []
    for row in outside:
        data = info(row)
        if not data.get('destScene') or not any(w['frame'] == 'room' for w in row['destination_witnesses']):
            continue
        peers = [peer for peer in inside if peer['name'] == data['destLocation']
                 and stem(peer['scene']) == data['destScene']
                 and info(peer).get('destLocation') == row['name']]
        oy.require(len(peers) == 1, f'Expected a unique reciprocal SV doorway for {row["name"]}')
        paired.append((row, peers[0]))
    paired_returns = {id(peer) for _, peer in paired}
    missing = [row for row in inside if id(row) not in paired_returns
               and info(row).get('destScene', '').startswith('town_')]
    return sorted(paired, key=lambda p: (p[1]['source_zone'], p[0]['name'])), missing


def classify(outer, inner, imported):
    room = inner['source_zone']
    if room == ACADEMY:
        return 'CE', ce.ACADEMY, 'CE Academy pair retained'
    if room == HOUSE:
        return 'OY', 'p1_ekhm', 'OY/PU retained in opening; release opening integration pending'
    if room in dy.ROOMS:
        return 'DY', dy.ROOMS[room], 'DY imported city shop pair retained'
    if outer['name'] == 'objects_un_a_w23observatory01_gate01_1':
        return 'stub', None, 'CE Zero Gate uses a placeholder; actual interior unavailable'
    area = imported.get(room)
    if not area:
        return 'blocked', None, 'interior unavailable in imported room inventory'
    if room not in ROOMS:
        return 'blocked', area, 'Area Zero or DLC exterior absent from the current release stage'
    if any(info(row).get('stopperFlag') for row in (outer, inner)):
        return 'blocked', area, 'original stopper needs a release flag producer; DU QA pair retained'
    if any(info(row)['fadeType'] not in ('black', 'gym') for row in (outer, inner)):
        return 'blocked', area, 'no matching fade mode in the native OY door'
    return 'UF', area, 'added to the opt-in release'


def endpoint(row, incoming, area):
    xyz, yaw = du.pose(row['scene'], row['node_path'])
    delta = info(incoming)['destOffset']
    oy.require(math.dist(xyz, row['source_xyz']) < .02 and abs(delta['x']) + abs(delta['y']) < .01,
               f'Unsupported SV doorway transform: {row["name"]}')
    return ce.endpoint(area, xyz, yaw, offset=delta['z'], evidence={'scene': row['scene'], 'name': row['name']})


def table(pairs, missing, statuses, historical):
    def xyz(point):
        return ', '.join(f'{v:.5f}' for v in point) if point is not None else '—'

    counts = Counter(tag for tag, _, _ in statuses.values())
    menus = sum(bool(info(row).get('shopId')) and not info(row).get('destScene')
                for row in du.inventory()['transitions'])
    lines = ['# Violet exterior doorway census', '',
             f'{len(pairs)} reciprocal pairs and {len(missing)} return-only candidates. '
             f'{menus} menu-only interactions have no destination and no scene transition.', '',
             '| Exterior source scene / door | Exterior XYZ | Interior scene / arrival point | '
             'Interior point XYZ | SV fade in / out | Destination offset in / out | Status |',
             '|---|---|---|---|---|---|---|']
    for outer, inner in pairs:
        _, area, state = statuses[inner['source_zone']]
        incoming, outgoing = info(outer), info(inner)
        lines.append(f'| `{stem(outer["scene"])}` / `{outer["name"]}` | {xyz(outer["source_xyz"])} '
                     f'| `{incoming["destScene"]}` / `{incoming["destLocation"]}` | {xyz(inner["source_xyz"])} '
                     f'| {incoming["fadeType"]} / {outgoing["fadeType"]} '
                     f'| {xyz(incoming["destOffset"].values())} / {xyz(outgoing["destOffset"].values())} '
                     f'| {state}{f" (`{area}`)" if area else ""} |')
    for row in sorted(missing, key=lambda r: r['source_zone']):
        data = info(row)
        lines.append(f'| `{data["destScene"]}` / `{data["destLocation"]}` | — '
                     f'| `{stem(row["scene"])}` / `{row["name"]}` | {xyz(row["source_xyz"])} '
                     f'| unknown / {data["fadeType"]} | unknown / {xyz(data["destOffset"].values())} '
                     '| Blocked. No placed exterior endpoint in Violet census. |')
    lines += ['', '## Historical CE stage', '', '| Route | Endpoints |', '|---|---|']
    for route, links in sorted(historical.items()):
        ends = ' ↔ '.join(f'`{area}` / `{key}`' for area, key in links)
        explanation = ' (QA stub)' if route.startswith('center-') or route in ('zero-gate', 'area-zero-descent') else ''
        lines.append(f'| {route}{explanation} | {ends} |')
    lines += ['', f'Counts by disposition: {dict(sorted(counts.items()))}.', '']
    return '\n'.join(lines).encode('utf-8')


def build(*, extra_checkpoints=None, classify_pair=classify, decorate=None, route_keys=None):
    pairs, missing = endpoints()
    imported = {r['room']: r['area'] for r in ce.read_json(KN / 'fo-rooms.json') if not r['fo_missing']}
    extra = {}
    if extra_checkpoints is not None:
        extra = {r['room']: r['area'] for r in ce.read_json(extra_checkpoints / 'fo-rooms.json') if not r['fo_missing']}
        oy.require(not imported.keys() & extra.keys(), 'Door room checkpoint ownership overlaps')
        imported.update(extra)
    statuses = {inner['source_zone']: classify_pair(outer, inner, imported) for outer, inner in pairs}
    oy.require(len(statuses) == len(pairs), 'Multiple exterior doors share one audited interior')
    existing = ce.read_json(ce.LEGACY_BASE / 'manifest.json')['doors']
    historical = {}
    for area, records in existing.items():
        for record in records:
            historical.setdefault(record['route'], []).append((area, record['key']))
    audit = table(pairs, missing, statuses, historical)
    routes = {inner['source_zone']: (endpoint(outer, inner, WORLD),
                                     endpoint(inner, outer, statuses[inner['source_zone']][1]))
              for outer, inner in pairs if statuses[inner['source_zone']][0] == 'UF'}
    oy.require(routes, 'No supported release doorway pairs')
    if decorate is not None:
        decorate(routes, pairs)
    records = ce.record_doors(routes, oy.door_donor(), prefix='uf_door', route_keys=route_keys)
    assets, door_files, rooms = {}, {}, {}
    for area, linked in records.items():
        body = ce.leaf([r['object'] for r in linked])
        for record, obj in zip(linked, scene.parse(body)['objects'], strict=True):
            glue = ce.door_blob(obj, 'trinity_GluePlugin')['payload']
            fields = [scene._str(glue, scene._ref(glue, f)) for f in ce.door_link_fields(glue)]
            oy.require(fields == [record['peer'], record['destination']], f'Route {record["route"]} changed on readback')
        ce.put_scene(door_files, ce.leaf_path(area), body)
    for room, (_, inside) in routes.items():
        area = inside['area']
        checkpoint = (extra_checkpoints if room in extra else KN) / area
        receipt = ce.read_json(checkpoint / 'manifest.json')
        oy.require(receipt['room'] == room, f'Imported room mismatch: {area}')
        for logical in ce.aliases(ce.root_path(area)):
            raw = ce.verified(checkpoint / 'romfs' / logical, receipt['files'][logical])
            oy.require(any(dep.endswith('/ce_doors_/ce_doors.trscn') for dep in scene.parse(raw)['deps']),
                       f'Imported room does not link its doorway leaf: {area}')
        for logical, entry in receipt['files'].items():
            if logical in door_files:
                continue
            source = checkpoint / 'romfs' / logical
            ce.verified(source, entry)
            previous = assets.setdefault(logical, (source, entry))
            oy.require(previous[1] == entry, f'Imported room members conflict: {logical}')
        rooms[area] = {'source': room, 'arrival': inside['arrival_xyz'], 'lights': du.light_rows()[room]}
    rows = {logical: {'size': row['size'], 'sha256': row['sha256']} for logical, (_, row) in assets.items()}
    rows.update({logical: {'size': len(raw), 'sha256': ce.digest(raw)} for logical, raw in door_files.items()})
    report = {'kind': 'uf_door_stage', 'files': rows, 'rooms': rooms, 'routes': routes,
              'audit_sha256': ce.digest(audit), 'dispositions': dict(Counter(tag for tag, _, _ in statuses.values())),
              'reciprocal': len(pairs), 'return_only': len(missing), 'legacy_ce': len(historical),
              'sv_identity': du.source.SV_SOURCE.identity(), 'native_verified': False}
    return assets, door_files, audit, report


def stage(out, check=False, *, builder=build):
    assets, doors, audit, report = builder()
    if check or out.exists():
        oy.require((out / 'manifest.json').read_bytes() == ce.json_bytes(report), 'UF stage manifest differs from rebuild')
        oy.require((out / 'audit.md').read_bytes() == audit, 'UF census differs from rebuild')
        staged(out)
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='uf-', dir=out.parent) as scratch:
            candidate = Path(scratch) / 'stage'
            for name, (source, _) in assets.items():
                target = oy.long(candidate / 'romfs' / name)
                os.makedirs(target.parent, exist_ok=True)
                source = os.fspath(source)
                os.link(source if source.startswith('\\\\?\\') else oy.long(source), target)
            for name, body in doors.items():
                target = oy.long(candidate / 'romfs' / name)
                os.makedirs(target.parent, exist_ok=True)
                target.write_bytes(body)
            (candidate / 'audit.md').write_bytes(audit)
            (candidate / 'manifest.json').write_bytes(ce.json_bytes(report))
            staged(candidate)
            candidate.rename(out)
    print(f'UF {out.name} verified: {report["reciprocal"]} reciprocal, {report["return_only"]} return-only, '
          f'{len(report["routes"])} release pairs, {len(report["files"])} members')


def staged(root):
    from ST_open_preflight import check_uf

    report = check_uf(root)
    for logical, row in report['files'].items():
        ce.verified(root / 'romfs' / logical, row)
    return report


def mount_rooms(packaged, root, registry, *, add_table=None, omit_exterior=()):
    """Compose rooms and the exterior leaf over the effective W21/QA mount."""
    from W21_inventory import fit
    from QY_seamless import replace
    from za_academy_area_registry import original_registry
    from W9_flat import Schema

    report = staged(root)
    mods = packaged / 'mods'
    station = mods / ce.MOD.split('/')[1] / 'romfs'
    world_leaf = set(ce.aliases(ce.leaf_path(WORLD)))
    _, reflection = original_registry()
    schema = Schema(reflection)
    registered = {row['areaInfo']['areaName'] for row in schema.decode(registry)['values']}
    oy.require(WORLD in registered and not (registered & report['rooms'].keys()), 'UF release registry ownership changed')
    positions = {area: meta['arrival'] for area, meta in report['rooms'].items()}
    lights = {area: meta['lights'] for area, meta in report['rooms'].items()}
    updated_registry = ce.add_areas(registry, reflection, positions, keep_all=True, lights=lights)
    leaves = []
    for logical in ce.aliases(ce.leaf_path(WORLD)):
        paths = list(mods.glob('*/romfs/' + logical))
        oy.require(len(paths) <= 1, f'Multiple effective world doorway leaves: {logical}')
        leaves.append(paths[0] if paths else None)
    oy.require(all(leaves) or not any(leaves), 'Only one world door alias is mounted')
    world_roots = []
    for logical in ce.aliases(ce.root_path(WORLD)):
        target, = mods.glob('*/romfs/' + logical)
        raw = target.read_bytes()
        linked = any(dep.endswith('/ce_doors_/ce_doors.trscn') for dep in scene.parse(raw)['deps'])
        oy.require(linked == all(leaves), f'World root and doorway leaf disagree: {logical}')
        world_roots.append((target, raw))
    for logical, entry in report['files'].items():
        if logical in world_leaf:
            continue
        source = root / 'romfs' / logical
        if logical in report.get('npc_tables', ()):
            oy.require(add_table is not None, 'UM room NPC tables need a release table merger')
            add_table(logical, source)
            continue
        matches = [fit(mod / 'romfs' / logical) for mod in mods.iterdir() if fit(mod / 'romfs' / logical).is_file()]
        if matches:
            oy.require(len(matches) == 1 and ce.digest(matches[0].read_bytes()) == entry['sha256'],
                       f'UF release member conflicts: {logical}')
            continue
        target = fit(station / logical)
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(oy.long(source), target)
    fresh = (root / 'romfs' / ce.leaf_path(WORLD)).read_bytes()
    if omit_exterior:
        leaf = scene.parse(fresh)
        leaf['objects'] = [obj for obj in leaf['objects'] if du.towns.root_name(obj) not in omit_exterior]
        fresh = ce.encode_scene(leaf)
    if all(leaves):
        old, alias = (path.read_bytes() for path in leaves)
        oy.require(old == alias, 'World door aliases disagree')
        merged = scene.parse(old)
        additions = scene.parse(fresh)['objects']
        names = {du.towns.root_name(o) for o in merged['objects']}
        oy.require(not names & {du.towns.root_name(o) for o in additions}, 'UF door name already mounted')
        merged['objects'].extend(additions)
        body = ce.encode_scene(merged)
    else:
        body = fresh
        leaves = [station / logical for logical in ce.aliases(ce.leaf_path(WORLD))]
        for target, raw in world_roots:
            replace(target, ce.add_leaf(raw, WORLD))
    for path in leaves:
        replace(path, body)
    return updated_registry


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('stage', 'check', 'specs', 'run'))
    parser.add_argument('plan', nargs='?', type=Path)
    parser.add_argument('--out', type=Path, default=STAGE)
    args = parser.parse_args(argv)
    if args.action in ('stage', 'check'):
        stage(args.out, check=args.action == 'check')
    elif args.action == 'specs':
        from UF_replay import specs
        specs()
    else:
        from UF_replay import run
        return run(args.plan)
    return 0


if __name__ == '__main__':
    sys.exit(main())
