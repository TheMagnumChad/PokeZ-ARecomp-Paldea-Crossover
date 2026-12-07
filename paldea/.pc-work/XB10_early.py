"""Consolidate the verified early entrance contact pairs in an unmounted layer."""
from pathlib import Path

import DU_interiors as du
import UF_doors as uf

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
T = Path('D:/Games/Paldea/temp/xb')
STAGE = P / 'xb10-early-doors-01'
ce = du.ce


def target(obj):
    data = ce.door_blob(obj, 'trinity_GluePlugin')['payload']
    return [ce.scene._str(data, ce.scene._ref(data, slot)) for slot in ce.door_link_fields(data)]


def main():
    base = ce.read_json(P / 'oy-doors-05/manifest.json')
    house = ce.read_json(P / 'oy-poco-door-01/manifest.json')['report']['doors']
    city = ce.read_json(T / 'mesagoza-door-pairs-xb6.json')['routes']
    city.update(ce.read_json(T / 'mesagoza-flat-pairs-xb7.json')['routes'])
    pairs = {'a_t01_i01':house, **{key:base['routes'][key] for key in ('a_t01_i02','a_w01_i01')}, **city}
    paths = [('p1_wrlv', P / 'oy-doors-05/romfs'), ('p1_msc1', P / 'xb-city-01' / ce.MOD.rstrip('/'))]
    objects = {area:ce.scene.parse((root / ce.leaf_path(area)).read_bytes())['objects'] for area,root in paths}
    keys = {'a_t01_i01':('oy_door00a','oy_door00b')}
    trusted = {inside['source_zone']:outside for outside,inside in uf.endpoints()[0]}
    for key,(outside, inside) in pairs.items():
        source = trusted[key]
        nodes = du.parsed(source['scene'])['objects']
        for at in source['node_path']:
            node = nodes[at]
            if node['type'] != 'trinity_ObjectTemplate':
                raise ValueError(f'Unverified entrance transform for {key}')
            nodes = node['children']
        if any(abs(a-b)>.025 for a,b in zip(outside['xyz'], source['source_xyz'],strict=True)):
            raise ValueError(f'Entrance position no longer matches source {key}')
        if key in keys:
            continue
        entrance, = [obj for obj in objects[outside['area']] if target(obj)[1] == inside['area']]
        keys[key] = ce.objects.name(entrance),target(entrance)[0]
    report=du.stage_doors(pairs,folder=STAGE,route_keys=keys)
    assert len({r['route'] for rows in report['doors'].values() for r in rows}) == 10
    print(f'{STAGE.name}: 10 reciprocal pairs, {len(report["files"])} files verified')


if __name__ == '__main__':
    main()
