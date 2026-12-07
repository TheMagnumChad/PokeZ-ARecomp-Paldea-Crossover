"""Append Paldea Fly contact boxes and flag triggers to the effective mounted tables."""
import json
import math
from pathlib import Path

import W25b_tests
import W6C_trigger as trigger
from W25_glaseado import REG

MAP = 'ik_event/bin/trigger/map/trigger_map_t2.bin'
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')


def inside(x, z, triangle):
    a, b, c = triangle
    area = (b[0]-a[0])*(c[2]-a[2]) - (b[2]-a[2])*(c[0]-a[0])
    if not area:
        return False
    return all(((v[0]-u[0])*(z-u[2]) - (v[2]-u[2])*(x-u[0])) / area >= 0
               for u, v in ((a, b), (b, c), (c, a)))


def boxes_for(row, footprints):
    rule = row['trigger']
    if rule['kind'] == 'town_entry':
        tris = footprints[rule['town_footprint']]
        xs, ys, zs = zip(*(p for tri in tris for p in tri))
        cell = 24
        # Keep sampled cells within the town footprint. Boundary slivers can wait
        # until the player is further inside the town.
        return [([x, (min(ys)+max(ys))/2, z], [cell, max(ys)-min(ys)+6, cell])
                for x in range(math.ceil(min(xs)), math.floor(max(xs))+1, cell)
                for z in range(math.ceil(min(zs)), math.floor(max(zs))+1, cell)
                if all(any(inside(x+dx, z+dz, t) for t in tris)
                       for dx, dz in ((0, 0), (-12, -12), (-12, 12), (12, -12), (12, 12)))]
    xyz = list(rule['anchor_xyz'])
    radius = rule['radius_m']
    half_y = rule['height_tolerance_m']
    # Three inscribed rectangles approximate the disk without extending past it.
    return [(xyz, [2*radius*math.cos(angle), 2*half_y, 2*radius*math.sin(angle)])
            for angle in (math.pi/8, math.pi/4, 3*math.pi/8)]


def layer(source):
    boxes, rows, story = [], [], []
    for row in source['rows']:
        if not row['enabled']:
            continue
        rule, flag = row['trigger'], row['enable_flag']
        command = {'code': 8, 'params': [flag, 'TRUE']}
        if rule['kind'] == 'story_completion':
            story.append({'source_event': rule['event'], 'prototype': rule['sv_proto'],
                          'command': command, 'id': row['id']})
            continue
        geometries = boxes_for(row, source['town_footprints'])
        if not geometries:
            raise ValueError(f"No contact boxes for {row['id']}")
        for i, (xyz, size) in enumerate(geometries):
            name = f"pos_pld_xg_visit_{row['id'].lower()}_{i:04}"
            boxes.append(dict(name=name, kind='contact', xyz=xyz, size=size, rot=[0, 0, 0]))
            rows.append(dict(kind=5, params=[name], branches=[
                dict(conds=[[dict(name='flag_condition', op=2, params=[flag])]], cmds=[[command]])]))
    assert len({b['name'] for b in boxes}) == len(boxes) == len(rows)
    return dict(mounted=False, boxes=boxes, rows=rows, story_completion_commands=story)


def merge(read, data):
    """The caller supplies effective member bytes and writes the returned overlays."""
    old_map, old_reg = read(MAP), read(REG)
    old = trigger.rows(old_map)
    existing = {tuple(row['params']): row for row in old if row['kind'] == 5 and row['params']}
    rows, boxes = [], []
    for row, box in zip(data['rows'], data['boxes'], strict=True):
        key = tuple(row['params'])
        if key != (box['name'],):
            raise ValueError('Contact box/trigger mismatch')
        if key in existing:
            if existing[key] != row:
                raise ValueError(f'Conflicting contact trigger {key}')
        else:
            rows.append(row)
            boxes.append(box)
    if not rows:
        return {}
    wildcard = next((i for i, row in enumerate(old) if row['kind'] == 5 and not row['params']), None)
    return {MAP: trigger.append(old_map, rows, before=wildcard),
            REG: W25b_tests.position_boxes(old_reg, boxes, area='p1_wrlv')}


if __name__ == '__main__':
    from W9_archive import Game

    source = json.loads((PRIVATE/'xg-travel-unlock-02/triggers.json').read_bytes())
    data = layer(source)
    with Game('za') as game:
        effective = {path: game.read_required(path) for path in (MAP, REG)}
    merged = merge(effective.__getitem__, data)
    assert set(merged) == set(effective) and not merge(merged.__getitem__, data)
    dest = PRIVATE/'xg-travel-unlock-03'
    dest.mkdir()
    with (dest/'contact.json').open('x', encoding='utf-8') as out:
        json.dump(data, out, indent=2)
    print(len(data['rows']), 'contact rows,', len(data['story_completion_commands']), 'story commands')
