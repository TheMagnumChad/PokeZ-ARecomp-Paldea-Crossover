import json
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
s=(P/'mailbox/run_za_rng_observation_12.py').read_text()
s=s.replace('za-rng-observation-12','za-rng-observation-13')
s=s.replace('2950:ZL:900,3000:RSTICK_LEFT:20','3000:RSTICK_LEFT:20,3150:ZL:900')
runner=P/'mailbox/run_za_rng_observation_13.py';runner.write_text(s)
spec=json.loads((P/'mailbox/za-rng-observation-run-spec-12.json').read_text())
spec.update(label='paldea-za-rng-observation-20261115-b',command=[r'C:\Games\Paldea\KarPur\python\python.exe',str(runner)])
(P/'mailbox/za-rng-observation-run-spec-13.json').write_text(json.dumps(spec,indent=2)+'\n')
r=P/'reports/za-rng-observation-12.json';v=json.loads(r.read_text())
v.update(image_review_pending=False,native_judge_observed=False,
         visual_review='Normal gate entry and aiming reached. Natural wild moved left of the reticle after the scripted turn; no native Judge or RNG event. Next script starts focus after the manual camera turn ends.')
r.write_text(json.dumps(v,indent=2)+'\n')
print('prepared focus after camera motion')
