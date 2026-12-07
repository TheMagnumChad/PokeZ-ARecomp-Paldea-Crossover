"""XA: Academy entrance (a_sch_entrance01 -> p1_acad) room-navmesh proof runner = XB11_proof's proven door round trip
+ the room navmesh stage xa-roomnav-p1_acad-03 (XA_room_nav3) + its two links added to the room root that XB11 composes
(so the door leaf and the navmesh links live in ONE root; no separate compose layer). Optional extra walker layers
(plan key 'xa_room_walker' = {'room': 'a_sch_entrance01', 'walkers': [layer dirs with romfs/]}) are added last.
  python XA_room_proof.py [--check] PLAN.json
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import XB11_proof as X  # noqa: E402

KEY = 'xa_room_walker'
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')


def overlay_members(value, walkers=()):
    from DU_interiors import ce, scene
    files = X.overlay_members(value)
    area, room = X.ROUTES[value]
    stage = PRIV / f'xa-roomnav-{room}-03'
    ov = json.loads((stage / 'xa-overlay.json').read_text(encoding='utf-8'))
    for rel, r in ov['files'].items():
        files[rel] = ce.verified(stage / 'romfs' / rel, {'size': r['bytes'], 'sha256': r['sha256']})
    for path in ce.aliases(ce.root_path(room)):            # add the navmesh links to the root XB11 composed
        src = files.get(path) or X.old.xb.group(X.city.LAYERS) / 'romfs' / path
        body = src if isinstance(src, (bytes, bytearray)) else Path(src).read_bytes()
        root = scene.parse(bytes(body))
        for link in ov['root_links']:
            if link not in root['deps']:
                root['objects'].append(scene.subscene(link))
                root['deps'].append(link)
        files[path] = ce.encode_scene(root)
    for layer in walkers:
        for f in (Path(layer) / 'romfs').rglob('*'):
            if f.is_file():
                files[f.relative_to(Path(layer) / 'romfs').as_posix()] = f
    return files


def overlay(value, romfs):
    plan = value if isinstance(value, dict) else {'room': value}
    for logical, body in overlay_members(plan['room'], plan.get('walkers', ())).items():
        target = Path(romfs) / logical
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(body, Path):
            os.link(body, target)
        else:
            with target.open('xb') as stream:
                stream.write(body)


def run(path, check):
    plan = json.loads(Path(path).read_text(encoding='utf-8'))
    value = plan[KEY] if isinstance(plan[KEY], dict) else {'room': plan[KEY]}
    files = overlay_members(value['room'], value.get('walkers', ()))
    if check:
        print(f"{value['room']}: {len(files)} overlay files checked (room navmesh + links in the composed root)")
        return 0
    if (X.old.xb.QA / plan['label']).exists() or os.environ.get('VP_TEST_HOST') != 'za-mh-75':
        raise ValueError('Expected fresh QA path on mh-75')
    import run_unified_za_qa as qa
    sys.modules['XA_room_proof'] = sys.modules[__name__]
    qa.LAYERS[KEY] = 'XA_room_proof'
    return qa.main(path)


if __name__ == '__main__':
    raise SystemExit(run(Path(sys.argv[-1]), '--check' in sys.argv))
