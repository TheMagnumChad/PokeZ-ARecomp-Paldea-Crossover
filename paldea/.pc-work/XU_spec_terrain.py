"""XU: before/after specs for the refined terrain colliders (xu-terrain-col-01), XA's walk route (vhn-77gs input:
arrival at the Cabo Poco court, full-stick UP 300 f over the curb onto the beach sand, DOWN 660 f back across the
court stone to the SV grass), from vhn-84b. Both mount XA's attributes (xa-col-attr-poco-03, as 77gs) and VY's lifted
heaps (vy26-lift|all: Physics 160 MB; stock 96 had 7 MB free in vhn-36e and the refined tiles add ~11.5 MB of
collider blocks), so the ONLY difference is xu-terrain-col-01 (mounted last: it must win over XA's copies of the 361
placeholder chunk paths).
  vhn-90xt1  before: 84b + walk + XA + lift
  vhn-90xt2  after:  90xt1 + xu-terrain-col-01
    XU_spec_terrain.py   (refuses existing labels)"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from LEAD_clone_vh import VH, clone  # noqa: E402

WALK = json.loads(Path(json.loads((VH / 'vhn-77gs-spec.json').read_text())['command'][-1]).read_text())
ADD = ['xa-col-attr-poco-03/xa-overlay.json', 'vy26-lift/vy26-lift.json|all']
LOOK = ('Look at the feet on every capture (sand f9000-9230, court stone ~f9330-9430, grass ~f9630-9880): {} '
        'Also: no fall-through or stutter on the curb and at the sand/stone edge; sand puffs on sand only.')


def spec(dst, purpose, add):
    if (VH / f'vhn-{dst}-spec.json').exists():
        raise SystemExit(f'vhn-{dst} exists; refusing')
    out = clone('84b', dst, purpose, add=add)
    s = json.loads(Path(out).read_text())
    pp = Path(s['command'][-1]); plan = json.loads(pp.read_text())
    plan['input'], plan['capture_frames'], plan['stop_frame'] = WALK['input'], WALK['capture_frames'], WALK['stop_frame']
    pp.write_text(json.dumps(plan))
    return out


if __name__ == '__main__':
    print(spec('90xt1', 'XU vhn-90xt1 (before): vhn-84b + XA walk route (77gs input/captures, stop 9950) + XA attrs + '
               'vy26-lift. ' + LOOK.format('the W4 colliders (0.5 m planar tolerance) leave soles up to ~7 cm into or '
                                           'above the visible slope in places (p95), mostly on the grass slope behind '
                                           'the court.'), ADD))
    print(spec('90xt2', 'XU vhn-90xt2 (after): vhn-90xt1 + xu-terrain-col-01 (tiles 04_01/05_01 colliders refined to '
               '0.1 m, XA terrain attrs on the new blocks). ' + LOOK.format('soles on the visible ground within ~2 cm '
                                                                           'everywhere on the route.'),
               ADD + ['xu-terrain-col-01/xu-terrain-col-01.json']))
