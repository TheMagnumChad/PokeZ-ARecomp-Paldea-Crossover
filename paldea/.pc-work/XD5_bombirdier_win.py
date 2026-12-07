"""XD5: Bombirdier win (b01) and reward (b02) specs, the Klawf b-step pattern on the XD3 base (mh-75 + pc6gc,
arrival (519, 385.26, -2313)). Post-run checks use the HIKOU route: FSYS_YMAP_SCENARIO_NUSI_HIKOU then _02 (b01);
FOOD_GET, picnic marker, FSYS_RIDE_SWIM_ENABLE, fed marker, EVENT_END (b02).
Chain: xd-bomb-a01 -> WF_site_save --capture-from xd-bomb-a01 --name xd-bomb-site --hour 10 -> xd-bomb-b01
       -> --capture-from xd-bomb-b01 --name xd-bomb-won -> xd-bomb-b02 (-> --capture-from xd-bomb-b02 --name xd-bomb-swim).
usage: XD5_bombirdier_win.py specs | run <plan.json> | check <plan.json>
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import XD3_bombirdier as XD3  # noqa: E402  (arrival + mh-75/pc6gc patches)

XD, XD2 = XD3.XD, XD3.XD2
SPECS = {'b01': ('xd-bomb-b01', 'site-xd-bomb-site'), 'b02': ('xd-bomb-b02', 'site-xd-bomb-won')}


def hikou_route():
    import UW_titans as uw
    routes = json.loads((uw.stage_path(uw.PRIVATE, 'stock') / 'routes.json').read_bytes())
    route, = [r for r in routes if r['key'] == 'HIKOU']
    return route


XD.klawf_route = hikou_route          # post_checks reads the route through this module global

SEE = {
    'b01': 'xd-bomb-b01: 2400-3000 Continue at the Open Sky arrival (ready-frame check); 3400-8800 Bombirdier HP drops, '
           'phase-1 KO, phase-2 Bombirdier, KO; log: one true write each FSYS_YMAP_SCENARIO_NUSI_HIKOU then _02; '
           '9950-10450 menu Save. Then: WF_site_save.py --capture-from xd-bomb-b01 --name xd-bomb-won',
    'b02': 'xd-bomb-b02: 2700-3100 Arven in front of the player; 3700-7300 Herba dialogue, picnic + feeding menu; log: '
           'FEVT_NUSHI_HIKOU_FOOD_GET, picnic marker, FSYS_RIDE_SWIM_ENABLE, fed marker, EVENT_END once each in order; '
           '7950-8450 Save. Then: WF_site_save.py --capture-from xd-bomb-b02 --name xd-bomb-swim',
}


def plans():
    base = XD2.plans()
    out = {}
    for tag, (label, seed) in SPECS.items():
        out[tag] = dict(base[tag], label=label, qa_save_seed=seed)
    return out


def write_specs():
    paths = []
    for tag, p in plans().items():
        XD.require(not (XD.QA / p['label']).exists() and not (XD.PRIVATE / 'runs' / p['label']).exists(), 'label in use')
        pp = HERE / f'XD5_{p["label"]}.json'
        pp.write_text(json.dumps(p, indent=1), encoding='utf-8')
        s = HERE / f'XD5_{p["label"]}-spec.json'
        s.write_text(json.dumps({
            'label': p['label'], 'cwd': HERE.as_posix(), 'timeout_seconds': 900,
            'purpose': f'XD Bombirdier step {tag} on {XD2.HOST} + {XD2.MEM}, VX shared build + candidate_layers '
                       f'{p["candidate_layers"]}. Hidden, muted, private save copy. ' + SEE[tag],
            'command': [XD.PY, '-B', Path(__file__).as_posix(), 'run', pp.as_posix()],
            'env': {'PYTHONIOENCODING': 'utf-8', 'SR_FAST_STAGE': '1', 'FT_BC': 'on', 'W4T_IDX': 'keep',
                    'VP_TEST_HOST': XD2.HOST, 'LARECOMP_APP_MEMORY_MB': XD2.MEM_MB},
        }, indent=1), encoding='utf-8')
        paths.append(s.as_posix())
    return paths


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'specs':
        r = hikou_route()
        assert r['feeding_unlock'] == 'FSYS_RIDE_SWIM_ENABLE' and [p['won_flag'] for p in r['phases']] == [
            'FSYS_YMAP_SCENARIO_NUSI_HIKOU', 'FSYS_YMAP_SCENARIO_NUSI_HIKOU_02']
        print('\n'.join(write_specs()))
    elif cmd == 'check':
        print(json.dumps(XD.static(json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig')))))
    elif cmd == 'run':
        raise SystemExit(XD.run(sys.argv[2]))
