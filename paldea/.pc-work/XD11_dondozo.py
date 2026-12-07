"""XD11 item 5: xd-dondozo-t02 = twin of XD9 xd-dondozo-t01 with
  - the phase-1 Dondozo spawn MOVED (x, y, z) to (1629.68, 49.23, -3978): ON the water surface (XU: 49.23 is SV's
    water surface with a water collider; 31.98 is the solid bed), 8 m south of SV's point and 14 m north of the tip
    of the land spit south of it (walkable 52.22 at z -3992, XU_ground);
  - the player arrival on that spit at (1629.68, 53.78, -3996) (= 52.28 + 1.5): 18 m from the spawn, inside lock-on
    distanceRange 20;
  - titan-scale-03d (03c: collision radii/capsules x scale, Dondozo swim depth -0.8 -> -4.1 m; + interaction = npc + 0.5).
No longer waits on the lake (it is water already); depends on t01 passing only.
Overlay key `move` {object: {sv: [x,y,z] as UN wrote it, to: [x,y,z]}} edits the spawner transform row (X/Y/Z) and
both un-titans-06 spawner scene payloads (12 xyz bytes), like XD9's `ground` but in all three axes.
usage: XD11_dondozo.py spec | dry | run <plan.json> | check <plan.json>   (spec is written, never queued)"""
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import XD9_titans as X9  # noqa: E402  (installs the XD/XD8/XD9 overlay chain)

XD = X9.XD
LABEL = 'xd-dondozo-t02'
OBJ = 'spn_un_titan_don_0001'
TO = [1629.68, 49.23, -3978.0]
ARRIVE = [1629.68, 53.78, -3996.0]
LAYER = 'titan-scale-03d'
_overlay9 = XD.overlay


def transform_xyz(raw, targets):
    import W9_boss_build as b
    from W9_flat import Schema
    from W9_flat_write import encode
    f32 = lambda v: struct.unpack('<f', struct.pack('<f', v))[0]  # noqa: E731
    schema = Schema((b.ZA / (b.T['transform'] + '.bfbs')).read_bytes())
    targets = {k: dict(zip('XYZ', map(f32, v))) for k, v in targets.items()}
    seen = {}

    def walk(o):
        if isinstance(o, dict):
            if o.get('Name') in targets:
                seen[o['Name']] = dict(o['Position'])
                o['Position'].update(targets[o['Name']])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    data = schema.decode(raw, enum_names=False)
    walk(data)
    XD.require(set(seen) == set(targets), f'XD11: transform rows missing {set(targets) - set(seen)}')
    body = encode(schema, data)
    old = schema.decode(raw, enum_names=False)
    walk(old)
    XD.require(schema.decode(body, enum_names=False) == old, 'XD11: transform edit changed more than the target rows')
    return body, seen


def overlay(value, overlay_romfs):
    value = dict(value)
    move = value.pop('move', {})
    state = _overlay9(value, overlay_romfs)
    out = Path(overlay_romfs)
    files = {}
    if move:
        cur = out / X9.TRANSFORM
        raw = cur.read_bytes() if cur.exists() else XD.served(overlay_romfs, X9.TRANSFORM)
        files[X9.TRANSFORM], old = transform_xyz(raw, {k: v['to'] for k, v in move.items()})
        for name, m in move.items():
            sv = struct.pack('<3f', *m['sv'])
            for rel in X9.scene_files(m['sv']):
                t = out / rel
                body = files.get(rel) or (t.read_bytes() if t.exists() else XD.served(overlay_romfs, rel))
                XD.require(body.count(sv) == 1, f'XD11: {name} xyz not unique in {rel}')
                files[rel] = body.replace(sv, struct.pack('<3f', *m['to']))
    for rel, body in files.items():
        t = out / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(body)
    return dict(state, move={k: v['to'] for k, v in move.items()}, xd11_files=sorted(files))


XD.overlay = overlay


def plan():
    p = json.loads((HERE / 'XD9_xd-dondozo-t01.json').read_text(encoding='utf-8'))
    p['label'] = LABEL
    sv = p[XD.KEY]['ground'][OBJ]['sv']
    p[XD.KEY] = dict(p[XD.KEY], titan_scale=LAYER, ground={}, arrival_xyz=ARRIVE, move={OBJ: {'sv': sv, 'to': TO}})
    p['xd9'] = dict(p['xd9'], depends='t01 pass; XD11 spawn on the 49.23 water surface + '
                    'titan-scale-03d swim depth')
    return p


SEE = ('xd-dondozo-t02: the Dondozo Titan (~30 m) spawns ON the lake water (surface 49.23) at (1629.68, 49.23, '
       '-3978) with titan-scale-03d (swim depth -4.1 m: about half the body under the surface). The player arrives on '
       'the land spit south of it at (1629.68, 53.78, -3996), 18 m away, and never enters the water. Expect at '
       '9300-10790: Dondozo swimming half-submerged (not standing on the bed 17 m down, not lying on top of the '
       'water), lock-on reaches it from the spit, Rogue HP bar, moves land.')


def main():
    cmd = sys.argv[1]
    if cmd == 'spec':
        spec = X9.write_spec(plan(), SEE, stem='XD11')
        d = json.loads(spec.read_text(encoding='utf-8'))
        d['command'][2] = Path(__file__).as_posix()          # this module installs the `move` overlay
        spec.write_text(json.dumps(d, indent=1), encoding='utf-8')
        print(spec)
    elif cmd == 'dry':
        print(LABEL, json.dumps(X9.dry(plan())))
    elif cmd == 'check':
        print(json.dumps(XD.static(json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig')))))
    elif cmd == 'run':
        raise SystemExit(XD.run(sys.argv[2]))


if __name__ == '__main__':
    main()
