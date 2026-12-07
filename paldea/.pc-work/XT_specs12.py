"""XT round 12: vhn-94hd3 / 94hn3 / 94wg3 = 94hd / 94hn / 94wg (trimmed, xn-chars-all-03) re-pointed to base
vhn-g-fe3930da70 (snapshot snap-fe3930da70) with xt-wild-paldea-02 instead of the Poco-only wild layer,
LARECOMP_W5R_ZONE_LOTTERY=1 kept. No LARECOMP_W5R_ALIVE_CAP: the cap module is not in any host yet; when VX packages
it, add LARECOMP_W5R_ALIVE_CAP=40 (user decision 2026-12-04, radius 50 m default).
Then BF_spec_lint, VY_preflight, VY_layer_collide; a failed spec is removed again.  Usage: XT_specs12.py
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
VH = Path('D:/Games/Paldea/temp/vh')
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
BASE, SNAP = 'vhn-g-fe3930da70', VH / 'snap-fe3930da70'
WILD = 'D:/Games/Paldea/pc-agent-20261114/private/xt-wild-paldea-02/xt-wild-paldea-02.json'
ARMS = (('94hd', '94hd3'), ('94hn', '94hn3'), ('94wg', '94wg3'))


def run(tool, spec):
    r = subprocess.run([PY, '-B', str(HERE / tool), str(spec)], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


for src, dst in ARMS:
    lab = f'vhn-{dst}'
    out = VH / f'{lab}-spec.json'
    assert not out.exists() and not (PRIV / 'unified-za-qa' / lab).exists() and not (PRIV / 'runs' / lab).exists(), lab
    s = json.loads((VH / f'vhn-{src}-spec.json').read_text())
    plan = json.loads(Path(s['command'][-1]).read_text())
    extra = [x for x in s['env']['VH_EXTRA'].split(';') if '/xt-wild-' not in x.replace('\\', '/')] + [WILD]
    s['env'].update(VH_OVERLAY=BASE, VH_EXTRA=';'.join(extra), LARECOMP_W5R_ZONE_LOTTERY='1')
    s['label'] = plan['label'] = lab
    s['purpose'] = plan['purpose'] = (f'XT12 {dst}: {src} on {BASE} with xt-wild-paldea-02 (all-Paldea SV+Compass rows, '
                                      'share-preserving pairs, no-spawn towns). Cap host pending: add '
                                      'LARECOMP_W5R_ALIVE_CAP=40 when it exists.')
    new_plan = SNAP / f'{lab}.json'
    assert not new_plan.exists()
    new_plan.write_text(json.dumps(plan))
    s['command'][-2] = (SNAP / 'run2.py').as_posix()
    s['command'][-1] = new_plan.as_posix()
    out.write_text(json.dumps(s, indent=1))
    res = {t: run(t, out) for t in ('BF_spec_lint.py', 'VY_preflight.py', 'VY_layer_collide.py')}
    ok = res['BF_spec_lint.py'][0] == 0 and res['VY_preflight.py'][0] == 0
    print(lab, 'lint', res['BF_spec_lint.py'][0], 'preflight', res['VY_preflight.py'][1][-90:], '| collide',
          res['VY_layer_collide.py'][0], res['VY_layer_collide.py'][1][-200:].replace('\n', ' '))
    if not ok:
        out.unlink()
        new_plan.unlink()
        print(lab, 'REMOVED (failed)')
