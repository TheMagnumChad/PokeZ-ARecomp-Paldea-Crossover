"""XT round 13: vhn-98tw, the town-boundary no-despawn run (static; nothing launches).

94hd (Poco Hill QA landing, outside Cabo Poco) re-pointed to base vhn-g-9746a72cee (snap-9746a72cee), VP_TEST_HOST
za-mh-75, xt-wild-paldea-02, LARECOMP_W5R_ZONE_LOTTERY=1, LARECOMP_W5SV=observe (logs "[w5sv] totals" every 300
presents, uncapped: cumulative wild-class commits and releases, so alive ~ wild commits - releases every ~5 s; nothing
logs a per-second wild-alive count before the cap host's "[wcap] alive" line). After landing: GL2-style walk legs
(ZL camera reset + STICK_UP 150 f) x 10 from f9600, heading = the camera's facing at landing (unverified; the first
captures show where it goes). Cabo Poco has no Pokemon Center; the nearest is Los Platos (East) ~400 m south, out of one
run's reach: a Center arm needs a Los Platos QA travel row (same method as xt-qa-row-01).
Pass: the wild totals keep rising/falling smoothly while the player crosses into the t01 footprint; no frame where
alive drops to ~0 at the boundary.  Usage: XT_spec13.py
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
VH = Path('D:/Games/Paldea/temp/vh')
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SNAP, BASE, LAB = VH / 'snap-9746a72cee', 'vhn-g-9746a72cee', 'vhn-98tw'
WILD = 'D:/Games/Paldea/pc-agent-20261114/private/xt-wild-paldea-02/xt-wild-paldea-02.json'

assert not (VH / f'{LAB}-spec.json').exists() and not (PRIV / 'unified-za-qa' / LAB).exists() \
    and not (PRIV / 'runs' / LAB).exists(), LAB
s = json.loads((VH / 'vhn-94hd-spec.json').read_text())
plan = json.loads(Path(s['command'][-1]).read_text())
travel = plan['input'].split(',9600:')[0]                      # boot + map + two Downs to the QA row + confirm
legs = ','.join(f'{9600 + 480 * i}:ZL:60,{9690 + 480 * i}:STICK_UP:150' for i in range(10))
plan.update(label=LAB, input=f'{travel},{legs}', capture_frames=[8900] + list(range(9600, 17100, 450))[:17])
assert len(plan['capture_frames']) <= 18
extra = [x for x in s['env']['VH_EXTRA'].split(';') if '/xt-wild-' not in x.replace('\\', '/')] + [WILD]
s['env'].update(VH_OVERLAY=BASE, VH_EXTRA=';'.join(extra), VP_TEST_HOST='za-mh-75', LARECOMP_W5SV='observe',
                LARECOMP_W5R_ZONE_LOTTERY='1')
s['label'] = LAB
s['purpose'] = plan['purpose'] = __doc__.split('\n\n')[1].replace('\n', ' ')[:600]
new_plan = SNAP / f'{LAB}.json'
assert not new_plan.exists()
new_plan.write_text(json.dumps(plan))
s['command'][-2], s['command'][-1] = (SNAP / 'run2.py').as_posix(), new_plan.as_posix()
spec = VH / f'{LAB}-spec.json'
spec.write_text(json.dumps(s, indent=1))
res = {t: subprocess.run([PY, '-B', str(HERE / t), str(spec)], capture_output=True, text=True)
       for t in ('BF_spec_lint.py', 'VY_preflight.py', 'VY_layer_collide.py')}
for t, r in res.items():
    print(t, r.returncode, (r.stdout + r.stderr).strip()[-160:].replace('\n', ' '))
if res['BF_spec_lint.py'].returncode or res['VY_preflight.py'].returncode:
    spec.unlink()
    new_plan.unlink()
    print(LAB, 'REMOVED (failed)')
