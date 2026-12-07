"""XT round 17: vhn-99cw, Cabo Poco city spawns walk (static; nothing launches).

Base vhn-g-84f11e411e (snap-84f11e411e), VP_TEST_HOST za-mh-75, VQ's pc6gc heap profile (vq-wh-pc.json|pc6gc, APP 6336,
render thread on as in VQ's 91f* runs). Mounts xt-city-spawns-03 (a superset of xt-wild-paldea-02: same route spawners
plus 138 city spots) + LARECOMP_W5R_ZONE_LOTTERY=1, seed xt-noon-1030-01. Travel: map, fly list, one Down (the court,
travel_position 2521.1,27.5,-729.3), confirm. Then 10 walk legs (ZL camera reset + STICK_UP 150 f) from f9600 with no A
press (no talk, so no Nemona challenge; inferred). Heading = camera facing at landing (unverified). The village lies
west of the court; spots on that line (city2-t01.tsv rows): 10 Fletchling/Starly 24 m, 3 Pawmi 42 m, 5 Pawmi 47 m,
1 Pawmi 60 m, 17 Wooper (rain only) 64 m, 16 Hoppip/Fidough 72 m, 12 Scatterbug 92 m; 20 Shellos 35 m SE at the shore.
Pass: those species standing at those spots; no spot inside a wall; route spawners still active beside them.
Usage: XT_spec17.py
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
VH = Path('D:/Games/Paldea/temp/vh')
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SNAP, BASE, LAB = VH / 'snap-84f11e411e', 'vhn-g-84f11e411e', 'vhn-99cw'
CITY = (PRIV / 'xt-city-spawns-03/xt-city-spawns-03.json').as_posix()

assert not (VH / f'{LAB}-spec.json').exists() and not (PRIV / 'unified-za-qa' / LAB).exists() \
    and not (PRIV / 'runs' / LAB).exists(), LAB
assert Path(CITY).exists(), CITY
s = json.loads((VH / 'vhn-91f0-spec.json').read_text())        # VQ's 84f11e411e spec carries the base and heap profile
plan = json.loads(Path(s['command'][-1]).read_text())
travel = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2680:A:10,3010:A:10'
legs = ','.join(f'{9600 + 480 * i}:ZL:60,{9690 + 480 * i}:STICK_UP:150' for i in range(10))
plan.update(label=LAB, input=f'{travel},{legs}', supplied_save_seed='xt-noon-1030-01',
            capture_frames=[8900, 9300] + list(range(9600, 14400, 300)))
assert len(plan['capture_frames']) <= 18, len(plan['capture_frames'])
extra = [x.replace('|pc6gc-full', '|pc6gc') for x in s['env']['VH_EXTRA'].split(';')] + [CITY]
assert any(x.endswith('vq-wh-pc.json|pc6gc') for x in extra)
for k in ('VH_PROFILE', 'LARECOMP_LOG_XFB_READS', 'LARECOMP_VK_PROF'):  # VQ's profiling switches, not needed here
    s['env'].pop(k, None)
s['env'].update(VH_OVERLAY=BASE, VH_EXTRA=';'.join(extra), VP_TEST_HOST='za-mh-75', VH_SEED='xt-noon-1030-01',
                LARECOMP_W5R_ZONE_LOTTERY='1', LARECOMP_SM_PICK_TRACE='1')
s['label'] = LAB
s['purpose'] = plan['purpose'] = __doc__.split('\n\n')[1].replace('\n', ' ')[:700]
new_plan = SNAP / f'{LAB}.json'
assert not new_plan.exists()
new_plan.write_text(json.dumps(plan))
s['command'][-2], s['command'][-1] = (SNAP / 'run2.py').as_posix(), new_plan.as_posix()
spec = VH / f'{LAB}-spec.json'
spec.write_text(json.dumps(s, indent=1))
res = {t: subprocess.run([PY, '-B', str(HERE / t), str(spec)], capture_output=True, text=True)
       for t in ('BF_spec_lint.py', 'VY_preflight.py', 'VY_layer_collide.py')}
for t, r in res.items():
    print(t, r.returncode, (r.stdout + r.stderr).strip()[-300:].replace('\n', ' '))
if res['BF_spec_lint.py'].returncode or res['VY_preflight.py'].returncode:
    spec.unlink()
    new_plan.unlink()
    print(LAB, 'REMOVED (failed)')
