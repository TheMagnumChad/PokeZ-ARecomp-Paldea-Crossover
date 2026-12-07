"""XD3: Open Sky Titan (Bombirdier) step (a) on the XD2 base (za-mh-75 + pc6gc, VX shared build + candidate_layers).

Bombirdier needs no new data layer: un-titans-06 (already in the candidate tier) holds both phases
(spn_pld_titan_bombirdier_01/_02, encounters btl_ect_pld_titan_bombirdier_01/_02, win flags
FSYS_YMAP_SCENARIO_NUSI_HIKOU(_02)), the W24 Arven at nushi_hikou_030 and the Bitter Herba -> FSYS_RIDE_SWIM_ENABLE row;
w9-bosses-cr02 holds the boss/encount/spawner rows. The only per-Titan piece is the travel arrival:
ARRIVAL = XU_ground.snap on tile 01_04 between phase 2 (6.4 m) and Arven (~7 m), +1.5 m lift (W9X rule).
Phase 1's SV point (527.2, 413.6, -2299.5) is 38 m above the Z-A collider (375.2): a01 looks up there to show
whether the perch exists and where Bombirdier actually stands.
usage: XD3_bombirdier.py specs | run <plan.json> | check <plan.json>
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import XD2_klawf as XD2  # noqa: E402  (patches XD_klawf.overlay/env_of for mh-75 + pc6gc)

XD = XD2.XD
ARRIVAL = (519.0, 385.26, -2313.0)            # snap(519, -2313) = 383.76 'collider' + 1.5
LABEL = 'xd-bomb-a01'
_arrival = XD.arrival
XD.arrival = lambda raw, position=ARRIVAL: _arrival(raw, position)   # overlay() calls the module global


def plan():
    p = dict(XD2.plans()['a01'], label=LABEL)
    ev = [e for f, e in XD.events(p['input'])
          if f < 9300]                                              # title, Continue, map travel; Klawf walk/fight dropped
    look = ['9300:RSTICK_UP:40', '9420:RSTICK_DOWN:20']             # pitch up to the SV phase-1 perch, then back
    fight = [e for f, e in XD.events(XD.base_plan()['input']) if 9800 <= f < 10800]   # same ZL lock + move cycles
    p['input'] = ','.join(ev + look + fight)
    p['capture_frames'] = [3400, 4200, 8800, 9350, 9450, 9600, 9850, 10000, 10300, 10700]
    p['xd'] = dict(p['xd'], profile=[9300, 10790, '70009d0114'])
    return p


SEE = ('xd-bomb-a01: 3400/4200 player on the Open Sky slope (tile 01_04) beside the W24 Arven spot; 9350/9450 camera '
       'up: is there a perch at +38 m and is Bombirdier on it or on the ground; 9850-10700 lock-on reticle + Bombirdier '
       'boss HP bar, moves hitting it. Fail = no Bombirdier, or it floats with no ground/perch under it.')


def write_specs():
    p = plan()
    XD.require(not (XD.QA / LABEL).exists() and not (XD.PRIVATE / 'runs' / LABEL).exists(), 'label in use')
    pp = HERE / f'XD3_{LABEL}.json'
    pp.write_text(json.dumps(p, indent=1), encoding='utf-8')
    s = HERE / f'XD3_{LABEL}-spec.json'
    s.write_text(json.dumps({
        'label': LABEL, 'cwd': HERE.as_posix(), 'timeout_seconds': 900,
        'purpose': f'XD Bombirdier step a on {XD2.HOST} + {XD2.MEM}, VX shared build + candidate_layers '
                   f'{p["candidate_layers"]} + XD overlay (arrival {ARRIVAL}). Hidden, muted, private save copy. ' + SEE,
        'command': [XD.PY, '-B', Path(__file__).as_posix(), 'run', pp.as_posix()],
        'env': {'PYTHONIOENCODING': 'utf-8', 'SR_FAST_STAGE': '1', 'FT_BC': 'on', 'W4T_IDX': 'keep',
                'VP_TEST_HOST': XD2.HOST, 'LARECOMP_APP_MEMORY_MB': XD2.MEM_MB},
    }, indent=1), encoding='utf-8')
    return s


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'specs':
        p = plan()
        f = [x for x, _ in XD.events(p['input'])]
        assert f == sorted(f) and f[-1] < p['stop_frame'] and p['capture_frames'][-1] < p['stop_frame']
        print(write_specs())
    elif cmd == 'check':
        print(json.dumps(XD.static(json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig')))))
    elif cmd == 'run':
        raise SystemExit(XD.run(sys.argv[2]))
