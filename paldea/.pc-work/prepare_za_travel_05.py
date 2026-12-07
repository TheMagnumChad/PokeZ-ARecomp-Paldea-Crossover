"""Prepare one bounded native travel-menu observation using our owned test harness."""
import json
from pathlib import Path

P = Path(r'D:\Games\Paldea\pc-agent-20261114')
source = (P/'mailbox/run_za_map_observation_04.py').read_text()
source = source.replace('za-map-observation-04', 'za-travel-observation-05')
source = source.replace("LARECOMP_FNPROF='1000:2700'", "LARECOMP_FNPROF='1000:3200'")
source = source.replace("2200:PLUS:20'", "2200:PLUS:20,2600:Y:10'")
source = source.replace("LARECOMP_SHOT_AT='900,1800,2300,2600'", "LARECOMP_SHOT_AT='2800,3100'")
source = source.replace("LARECOMP_WINDOW_SHOT='2800'", "LARECOMP_WINDOW_SHOT='3300'")
source = source.replace('frame_02600.png', 'frame_03100.png')
runner = P/'mailbox/run_za_travel_observation_05.py'
runner.write_text(source)
spec = {'cwd':str(P), 'timeout_seconds':330,
        'purpose':'Hidden vanilla ZA travel-menu observation on a fresh private save; no scripted ball throw; originals read-only',
        'label':'paldea-za-travel-observation-20261115-a',
        'command':[r'C:\Games\Paldea\KarPur\python\python.exe',str(runner)]}
(P/'mailbox/za-travel-observation-run-spec-05.json').write_text(json.dumps(spec,indent=2)+'\n')
report = P/'reports/za-map-observation-04.json'
record = json.loads(report.read_text())
record.update(map_image_review_pending=False, requested_map_reached=True,
              visual_review='Native PLUS map shows player at the Pokemon Center and ordinary wild-zone travel spots.')
report.write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'prepared':str(runner),'map_04_reviewed':True}))
