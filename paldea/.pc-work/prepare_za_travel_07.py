import json
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
s=(P/'mailbox/run_za_travel_observation_06.py').read_text()
s=s.replace('za-travel-observation-06','za-travel-observation-07')
s=s.replace("LARECOMP_FNPROF='1000:3200'","LARECOMP_FNPROF='1000:5500'")
s=s.replace("2850:MINUS:10'", "2850:MINUS:10,3100:DOWN:8,3150:DOWN:8,3200:DOWN:8,3250:DOWN:8,3350:A:8,3700:A:8,4100:A:8'")
s=s.replace("LARECOMP_SHOT_AT='2800,3100'","LARECOMP_SHOT_AT='3500,3900,4600,5300'")
s=s.replace("LARECOMP_WINDOW_SHOT='3300'","LARECOMP_WINDOW_SHOT='5600'")
s=s.replace('frame_03100.png','frame_05300.png')
runner=P/'mailbox/run_za_travel_observation_07.py';runner.write_text(s)
spec=json.loads((P/'mailbox/za-travel-observation-run-spec-06.json').read_text())
spec.update(label='paldea-za-travel-observation-20261115-c',command=[r'C:\Games\Paldea\KarPur\python\python.exe',str(runner)],
            purpose='Hidden vanilla ZA normal menu travel to the first wild zone on a fresh private save; no ball throw; originals protected')
(P/'mailbox/za-travel-observation-run-spec-07.json').write_text(json.dumps(spec,indent=2)+'\n')
r=P/'reports/za-travel-observation-06.json';v=json.loads(r.read_text())
v.update(map_image_review_pending=False,travel_filter_reached=True,
         visual_review='Normal filter popup verified: All, Facilities, Pokemon Centers, Cafes, Zones, Cancel. Zones is four downward presses.')
r.write_text(json.dumps(v,indent=2)+'\n')
print('prepared normal zone travel observation')
