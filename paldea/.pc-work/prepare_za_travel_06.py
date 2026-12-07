import json
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
s=(P/'mailbox/run_za_travel_observation_05.py').read_text()
s=s.replace('za-travel-observation-05','za-travel-observation-06')
s=s.replace('2600:Y:10\'','2600:Y:10,2850:MINUS:10\'')
runner=P/'mailbox/run_za_travel_observation_06.py';runner.write_text(s)
spec=json.loads((P/'mailbox/za-travel-observation-run-spec-05.json').read_text())
spec.update(label='paldea-za-travel-observation-20261115-b',command=[r'C:\Games\Paldea\KarPur\python\python.exe',str(runner)])
(P/'mailbox/za-travel-observation-run-spec-06.json').write_text(json.dumps(spec,indent=2)+'\n')
r=P/'reports/za-travel-observation-05.json';v=json.loads(r.read_text())
v.update(map_image_review_pending=False,travel_spots_list_reached=True,
         visual_review='Native Y travel list is open. MINUS is labeled as the current All travel spots filter.')
r.write_text(json.dumps(v,indent=2)+'\n')
print('prepared filter menu observation')
