"""Preflight and replay one already staged Mesagoza sandwich-shop door."""
import os
from pathlib import Path
import sys

from XB3_proof import MEM, ce, route, xb

KEY = 'xb9_shop'
CITY = 'p1_msc1'
ROOM = 'p1_dys3'
LAYERS = ['oy-doors-05', 'xb-ce-01', 'xb-city-01']
TMP = Path('D:/Games/Paldea/temp/xb')


def overlay_files():
    from probe_world_resources import _Budget, _Reader
    from za_academy_area_registry import info_name

    files = xb.group(LAYERS) / 'romfs'
    for area, peer in ((CITY, ROOM), (ROOM, CITY)):
        for logical in ce.aliases(ce.leaf_path(area)):
            objects = ce.scene.parse((files / logical).read_bytes())['objects']
            destinations = []
            for obj in objects:
                data = ce.door_blob(obj, 'trinity_GluePlugin')['payload']
                destinations.append(ce.scene._str(data, ce.scene._ref(data, ce.door_link_fields(data)[1])))
            if destinations.count(peer) != 1:
                raise ValueError(f'Expected exact reciprocal shop contact: {logical}')
        if not any((files / path).is_file() for path in ce.aliases(ce.root_path(area))):
            raise ValueError(f'Expected scene root for {area}')
    reg = 'world/ik_data/field/area/field_scene_area/field_scene_area_array.bin'
    reader = _Reader(memoryview((files / reg).read_bytes()), _Budget())
    names = [info_name(reader.table(at).child(0, required=True), 0)
             for at in reader.root.vector(0, 256, required=True)]
    if not all(names.count(area) == 1 for area in (CITY, ROOM)):
        raise ValueError('City or sandwich-room registration missing')
    endpoints = ce.read_json(TMP / 'mesagoza-door-pairs-xb6.json')['routes']['a_c01_sandwich03']
    x,y,z = endpoints[0]['arrival_xyz']
    out = route(CITY, [x,y+.25,z])
    memory = ce.read_json(MEM / 'vq-wh-pc.json')
    for logical, stamp in memory['variants']['pc6gc'].items():
        out[logical] = ce.verified(MEM / 'pc6gc/romfs' / logical,
                                  {'size':stamp['bytes'],'sha256':stamp['sha256']})
    return out


def overlay(value, romfs):
    if value is not True:
        raise ValueError('Unexpected XB9 proof overlay')
    for relative, body in overlay_files().items():
        path = Path(romfs) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(body)


def main(path, check):
    plan = ce.read_json(path)
    if plan.get(KEY) is not True or not plan.get('shared_build') or plan.get('candidate_layers') != LAYERS:
        raise ValueError('Wrong shop proof mount configuration')
    files = overlay_files()
    if check:
        print(f'Shop reciprocal scene, registry and {len(files)} overlay files checked.')
        return 0
    if (xb.QA / plan['label']).exists() or os.environ.get('VP_TEST_HOST') != 'za-mh-75':
        raise ValueError('Expected fresh QA path and mh-75')
    import run_unified_za_qa as qa
    sys.modules['XB9_shop_proof'] = sys.modules[__name__]
    qa.LAYERS[KEY] = 'XB9_shop_proof'
    result = qa.main(path)
    if result:
        return result
    log = (xb.QA / plan['label'] / 'romfs-reads.log').read_text(errors='replace')
    if not all(any(root in log for root in ce.aliases(ce.root_path(area))) for area in (CITY, ROOM)):
        raise ValueError('Native city or shop scene read missing')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(Path(sys.argv[-1]), '--check' in sys.argv))
