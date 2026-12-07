"""XD12 item 4: the second variant for Bombirdier, Orthworm and Iron Treads, so each Titan has both like Klawf
(t01 = SV point, t02 = grounded). XD9's xd-bomb-t01 / xd-orth-t01 / xd-treads-t01 already GROUND the phase-1 spawn;
these twins keep SV's own phase-1 height (ground = {}) and are otherwise identical (arrival, layers, frames):
  xd-bomb-t02   Bombirdier p1 at SV +38 m (airborne entrance point)
  xd-orth-t02   Orthworm p1 at SV -3.2 m (burrowed)
  xd-treads-t02 Iron Treads p1 at SV +50 m (drop-in point)
Use them to see what Z-A does with an off-ground Titan spawn (fall / snap / hang). Not queued.
usage: XD12_twins.py specs | dry"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import XD9_titans as X9  # noqa: E402

TWINS = {'xd-bomb-t01': 'xd-bomb-t02', 'xd-orth-t01': 'xd-orth-t02', 'xd-treads-t01': 'xd-treads-t02'}


def plans():
    out = []
    for src, label in TWINS.items():
        p = json.loads((HERE / f'XD9_{src}.json').read_text(encoding='utf-8'))
        sv = {k: v['sv'] for k, v in p[X9.XD.KEY]['ground'].items()}
        p['label'] = label
        p[X9.XD.KEY] = dict(p[X9.XD.KEY], ground={})
        p['xd9'] = dict(p['xd9'], depends=f'{src} grounded twin; SV-height spawn {sv}')
        see = (f'{label} = {src} with the phase-1 Titan left at SV\'s own height {sv} (the scripted-entrance start, '
               f'off the ground). Expect: whatever Z-A does with an off-ground spawn (fall to the ground, hang in '
               f'the air or inside the terrain); compare with {src} (grounded). Depends on t01 passing.')
        out.append((p, see))
    return out


if __name__ == '__main__':
    if sys.argv[1] == 'specs':
        for p, see in plans():
            s = X9.write_spec(p, see, stem='XD12')
            d = json.loads(s.read_text(encoding='utf-8'))
            d['purpose'] = d['purpose'].replace('Titan spawner on ground, ', 'Titan spawner at SV height, ')
            s.write_text(json.dumps(d, indent=1), encoding='utf-8')
            print(s)
    elif sys.argv[1] == 'dry':
        for p, _ in plans():
            print(p['label'], json.dumps(X9.dry(p)))
