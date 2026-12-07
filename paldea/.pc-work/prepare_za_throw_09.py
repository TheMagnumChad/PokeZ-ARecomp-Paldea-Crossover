import json
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
s=(P/'mailbox/run_za_throw_observation_08.py').read_text()
s=s.replace('za-throw-observation-08','za-throw-observation-09')
s=s.replace("LARECOMP_FNPROF='1000:3300'", "LARECOMP_FNPROF='1000:4300'")
s=s.replace('2200:STICK_UP:150,2500:ZL:300,2500:ZR:120,3000:X:10',
            '2200:A:8,2900:STICK_UP:120,3300:ZL:500,3300:ZR:150,4000:X:10')
s=s.replace("LARECOMP_SHOT_AT='2000,2400,2550,2800,3200'", "LARECOMP_SHOT_AT='2800,3200,3350,3700,4200'")
s=s.replace("LARECOMP_WINDOW_SHOT='3400'", "LARECOMP_WINDOW_SHOT='4400'")
s=s.replace('frame_03200.png','frame_04200.png')
runner=P/'mailbox/run_za_throw_observation_09.py';runner.write_text(s)
spec=json.loads((P/'mailbox/za-throw-observation-run-spec-08.json').read_text())
spec.update(label='paldea-za-throw-observation-20261115-b',command=[r'C:\Games\Paldea\KarPur\python\python.exe',str(runner)])
(P/'mailbox/za-throw-observation-run-spec-09.json').write_text(json.dumps(spec,indent=2)+'\n')
r=P/'reports/za-throw-observation-08.json';v=json.loads(r.read_text())
v.update(image_review_pending=False,ordinary_throw_visually_verified=True,native_judge_observed=False,
         visual_review='Own auto-save reliably reloads at Wild Zone1 gate. Movement stops at the gate, whose native UI requires A Enter. Normal ZR release spent one Poke Ball (13 to12); no wild was struck and no Judge entry was observed.')
r.write_text(json.dumps(v,indent=2)+'\n')
print('prepared gate admission and one ordinary throw')
