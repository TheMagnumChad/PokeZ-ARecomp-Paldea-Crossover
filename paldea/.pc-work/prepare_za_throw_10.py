import json
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
s=(P/'mailbox/run_za_throw_observation_09.py').read_text()
s=s.replace('za-throw-observation-09','za-throw-observation-10')
s=s.replace("LARECOMP_FNPROF='1000:4300'", "LARECOMP_FNPROF='1000:4700'")
s=s.replace('2200:A:8,2900:STICK_UP:120,3300:ZL:500,3300:ZR:150,4000:X:10',
            '2200:STICK_UP:150,2450:A:10,3100:STICK_UP:120,3500:ZL:500,3500:ZR:150,4400:X:10')
s=s.replace("LARECOMP_SHOT_AT='2800,3200,3350,3700,4200'", "LARECOMP_SHOT_AT='2400,2900,3400,3550,3900,4600'")
s=s.replace("LARECOMP_WINDOW_SHOT='4400'", "LARECOMP_WINDOW_SHOT='4800'")
s=s.replace('frame_04200.png','frame_04600.png')
runner=P/'mailbox/run_za_throw_observation_10.py';runner.write_text(s)
spec=json.loads((P/'mailbox/za-throw-observation-run-spec-09.json').read_text())
spec.update(label='paldea-za-throw-observation-20261115-c',command=[r'C:\Games\Paldea\KarPur\python\python.exe',str(runner)])
(P/'mailbox/za-throw-observation-run-spec-10.json').write_text(json.dumps(spec,indent=2)+'\n')
r=P/'reports/za-throw-observation-09.json';v=json.loads(r.read_text())
v.update(image_review_pending=False,native_judge_observed=False,gate_admission_reached=False,
         visual_review='Native image shows A Enter only after approaching the gate. Earlier A from the travel arrival position was out of interaction range. No Judge event; next script approaches before A.')
r.write_text(json.dumps(v,indent=2)+'\n')
print('prepared approach-before-interact gate control')
