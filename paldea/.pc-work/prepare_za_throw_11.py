import json
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
s=(P/'mailbox/run_za_throw_observation_10.py').read_text()
s=s.replace('za-throw-observation-10','za-throw-observation-11')
s=s.replace('2200:STICK_UP:150,2450:A:10,3100:STICK_UP:120,3500:ZL:500,3500:ZR:150,4400:X:10',
            '2200:STICK_UP:150,2450:A:10,2950:ZL:900,3000:RSTICK_LEFT:20,3300:ZR:150,4200:X:10')
s=s.replace("LARECOMP_SHOT_AT='2400,2900,3400,3550,3900,4600'", "LARECOMP_SHOT_AT='2900,3100,3350,3700,4400'")
s=s.replace('frame_04600.png','frame_04400.png')
runner=P/'mailbox/run_za_throw_observation_11.py';runner.write_text(s)
spec=json.loads((P/'mailbox/za-throw-observation-run-spec-10.json').read_text())
spec.update(label='paldea-za-throw-observation-20261115-d',command=[r'C:\Games\Paldea\KarPur\python\python.exe',str(runner)])
(P/'mailbox/za-throw-observation-run-spec-11.json').write_text(json.dumps(spec,indent=2)+'\n')
r=P/'reports/za-throw-observation-10.json';v=json.loads(r.read_text())
v.update(image_review_pending=False,native_judge_observed=False,gate_admission_reached=True,
         visual_review='Native gate entry succeeded and rotates the camera right toward the adjacent sidewalk. Subsequent forward movement faces a building; a natural Fletchling is visible by the car to the left. Next input keeps arrival position and turns the camera toward it before focusing/throwing.')
r.write_text(json.dumps(v,indent=2)+'\n')
print('prepared native camera correction before focused throw')
