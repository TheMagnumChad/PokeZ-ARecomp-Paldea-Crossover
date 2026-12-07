"""Seal direct Paldea counter contacts against the selected CH and QY inputs."""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import CH_services
import QY_seamless as qy
from DU_interiors import publish

KIND = 'ts-center-contacts-01'
CENTER_MENU = 'W25C_qy_center'


def verify_stock(raw, items):
    actual = [(name, rows) for name, rows in qy.ch.lineup_rows(raw)
              if name.startswith(qy.ch.SHOP_PREFIX)]
    expected = [
        (f'{qy.ch.SHOP_PREFIX}{badges}_lineup', [
            (r['za_item'], r['sort'], [r['flag']] if r['flag'] else [])
            for r in items if r['badges'] <= badges])
        for badges in range(9)]
    qy.require(actual == expected, 'Center Mart differs from the selected SV/W19 badge and item gates')


def build(ch_root, qy_root):
    ch, members, stamp = CH_services.read_stage(ch_root)
    service = qy.read_stage(qy_root)
    prefix = f'mods/{CH_services.MOD}/romfs/'
    mart = json.loads(members['mart.json'])
    verify_stock(members[prefix + qy.ch.LINEUP], mart['items'])
    actors = qy.ch.actor_rows(json.loads(members['positions.json']))
    groups = defaultdict(list)
    for actor in actors:
        if actor['area'] in service['rooms']:
            groups[actor['area']].append(actor)

    talk = {row['params'][0]: row for row in qy.trigger.rows(members[prefix + qy.ch.TALK])
            if row['kind'] == 1 and row['params'] and row['params'][0].startswith('npc_ch_service_')}
    all_points = []
    for area, rows in sorted(groups.items()):
        centers = defaultdict(set)
        for actor in rows:
            centers[actor['parent']].add(actor['role'])
            event = qy.ch.HEAL if actor['role'] == 'nurse' else qy.ch.MART
            branch, = talk[actor['npc']]['branches']
            qy.require(branch['cmds'] == [[{'code': 22, 'params': [qy.hc.HOST, event]}]],
                       f'Center actor dispatch changed for {actor["npc"]}')
        qy.require(all(roles == {'nurse', 'clerk'} for roles in centers.values())
                   and len(rows) == 2 * len(centers), f'Incomplete paired Center census for {area}')
        all_points.extend(qy.hm.counter_points(rows, area, 'tsc' if area == qy.ce.CITY else 'tsw'))

    existing = [p for p in service['points'] if p['kind'] == 'counter']
    reused = 0
    aliases = []
    for point in existing:
        matches = [p for p in all_points if p['role'] == point['role']
                   and math.hypot(p['xyz'][0] - point['xyz'][0], p['xyz'][2] - point['xyz'][2]) < .05]
        if matches:
            match, = matches
            if match['area'] == point['area']:
                match.update(name=point['name'], xyz=point['xyz'], yaw=point['yaw'], size=point['size'])
            else:
                # Mesagoza South is also reachable on the field side of the gate.
                aliases.append(dict(point, event=match['event']))
            reused += 1
    points = [p for p in service['points'] if p['kind'] != 'counter'] + all_points + aliases
    qy.require(len({p['name'] for p in points}) == len(points), 'Service contact name collision')
    donor, display = qy.hm.pos_donors()
    files = {f'points/{area}.trscn': qy.ce.leaf([
        qy.hm.pos_object(donor, display, p['name'], p['xyz'], p['yaw'], p['size'])
        for p in points if p['area'] == area]) for area in service['rooms']}
    return files, dict(kind=KIND, ch_manifest=stamp,
                       qy_manifest=qy.ce.digest((qy_root / 'manifest.json').read_bytes()),
                       centers=len(all_points) // 4, reused=reused, aliases=len(aliases),
                       points=points, variant=ch['variant'])


def apply(root, qy_root, service, ch_root):
    receipt = qy.ce.read_json(root / 'manifest.json')
    qy.require(receipt['kind'] == KIND
               and receipt['qy_manifest'] == qy.ce.digest((qy_root / 'manifest.json').read_bytes())
               and receipt['ch_manifest'] == qy.ce.digest((ch_root / 'manifest.json').read_bytes()),
               'TS was staged against different Center inputs')
    leaves = {area: qy.ce.verified(root / 'romfs' / f'points/{area}.trscn',
                                 receipt['files'][f'points/{area}.trscn']) for area in service['rooms']}
    old_names = {p['name'] for p in service['points'] if p['kind'] == 'counter'}
    old_results = {str(service['menus'][CENTER_MENU]['base'] + i) for i in range(2)}
    triggers = [row for row in service['triggers']
                if not (row['kind'] == 4 and row['params'][0] in old_names)
                and not (row['kind'] == 10 and row['params'][0] == qy.hc.HOST
                         and row['params'][1] in old_results)]
    triggers.extend(qy.hm.trigger_rows([p for p in receipt['points'] if p['kind'] == 'counter']))
    menus = {key: value for key, value in service['menus'].items() if key != CENTER_MENU}
    return dict(service, points=receipt['points'], menus=menus, triggers=triggers), leaves


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('stage', 'check'))
    parser.add_argument('--ch', required=True, type=Path)
    parser.add_argument('--qy', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    files, metadata = build(args.ch, args.qy)
    if args.command == 'stage' and not args.out.exists():
        publish(args.out, files, metadata)
    receipt = qy.ce.read_json(args.out / 'manifest.json')
    qy.require({k: v for k, v in receipt.items() if k != 'files'} ==
               json.loads(qy.ce.json_bytes(metadata)), 'TS manifest differs from selected inputs')
    service, leaves = apply(args.out, args.qy, qy.read_stage(args.qy), args.ch)
    qy.require(all(leaves[area] == files[f'points/{area}.trscn'] for area in leaves),
               'TS contact scene differs on readback')
    print(f'TS: {receipt["centers"]} centers, {len(service["points"])} contacts, '
          f'{len(service["triggers"])} triggers')


if __name__ == '__main__':
    main()
