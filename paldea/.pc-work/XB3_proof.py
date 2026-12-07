"""Static proof setup for the two Cabo Poco doors on mh-75."""
import json
import os
from pathlib import Path
import sys

import CE_transitions as ce
import XB_replay_round2 as xb
from EK5_stage import BED_LANDING
from JH_ek5_run import STOCK_LIGHTS
from za_w4_area_layer import route

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
SHARED = Path('D:/Games/Paldea/shared-build')
XJ = P / 'vp-overlays/xj2-ek5-out/romfs'
MEM = P / 'vq-wh-pc'
HOUSE = 'p1_ekhm'
WORLD = 'p1_wrlv'
SECOND = 'p1_um06'
KEY = 'xb3_door'


def materials(which):
    from probe_world_resources import _Budget, _Reader
    from za_academy_area_registry import info_name, original_registry

    stock = ce.read_json(SHARED / 'current.json')
    registry = ce.read_json(P / 'xb-ce-01/manifest.json')['registry_file'].split('/romfs/', 1)[1]
    if which == 'player':
        room = HOUSE
        location = BED_LANDING
        files = {p.relative_to(XJ).as_posix(): p for p in XJ.rglob('*') if p.is_file()}
        area_body = (Path(stock['mods']['academy-area-registry']) / 'romfs' / registry).read_bytes()
        reader = _Reader(memoryview(area_body), _Budget())
        names = [info_name(reader.table(at).child(0, required=True), 0)
                 for at in reader.root.vector(0, 256, required=True)]
        if names.count(WORLD) != 1 or names.count(HOUSE) > 1:
            raise ValueError('Unexpected shared Cabo Poco registry')
        if HOUSE not in names:
            area_body = ce.add_areas(area_body, original_registry()[1], {HOUSE: BED_LANDING},
                                     keep_all=True, lights={HOUSE: STOCK_LIGHTS})
        files[registry] = area_body
    elif which == 'second':
        room = SECOND
        xb.SOURCE, xb.ROOM = 'a_t01_i02', room
        xb.check({'shared_build': True, 'candidate_layers': xb.LAYERS, xb.KEY: {'position': xb.start()}})
        location = ce.read_json(xb.STAGE / 'manifest.json')['routes']['a_t01_i02'][1]['arrival_xyz']
        candidate = xb.group(xb.LAYERS) / 'romfs'
        files = {registry: xb.room_registry(candidate)[1]}
    else:
        raise ValueError('Unexpected Cabo Poco door')

    files.update(route(room, location))
    memory = ce.read_json(MEM / 'vq-wh-pc.json')
    for logical, stamp in memory['variants']['pc6gc'].items():
        files[logical] = ce.verified(MEM / 'pc6gc/romfs' / logical, {'size': stamp['bytes'], 'sha256': stamp['sha256']})
    if which == 'player':
        for area, peer in ((HOUSE, WORLD), (WORLD, HOUSE)):
            for logical in ce.aliases(ce.leaf_path(area)):
                members = ce.scene.parse(files[logical].read_bytes())['objects']
                for obj in members:
                    raw = ce.door_blob(obj, 'trinity_GluePlugin')['payload']
                    if ce.scene._str(raw, ce.scene._ref(raw, ce.door_link_fields(raw)[1])) == peer:
                        break
                else:
                    raise ValueError(f'No house contact {area} to {peer} in {logical}')
    return room, files


def overlay(which, romfs):
    _, files = materials(which)
    for logical, content in files.items():
        target = Path(romfs) / logical
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, Path):
            os.link(content, target)
        else:
            with target.open('xb') as stream:
                stream.write(content)


def main(path, check):
    plan = ce.read_json(path)
    which = plan[KEY]
    room, files = materials(which)
    if check:
        print(f'{room}: validated {len(files)} overlay members')
        return 0
    if (xb.QA / plan['label']).exists() or os.environ.get('VP_TEST_HOST') != 'za-mh-75':
        raise ValueError('Expected fresh QA path and mh-75')
    import run_unified_za_qa as qa
    sys.modules['XB3_proof'] = sys.modules[__name__]
    qa.LAYERS[KEY] = 'XB3_proof'
    result = qa.main(path)
    if result:
        return result
    log = (xb.QA / plan['label'] / 'romfs-reads.log').read_text(errors='replace')
    for area in (room, WORLD):
        if not any(name in log for name in ce.aliases(ce.root_path(area))):
            raise ValueError(f'No native scene read for {area}; review the proof captures')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(Path(sys.argv[-1]), '--check' in sys.argv))

