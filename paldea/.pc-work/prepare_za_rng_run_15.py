import json
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
s=(P/'mailbox/run_za_rng_observation_14.py').read_text()
s=s.replace('za-rng-observation-14','za-rng-observation-15')
s=s.replace('za-judge-profiler-observer-08','za-judge-profiler-observer-09')
s=s.replace('za-judge-rng-observer-fixture-08.json','za-judge-rng-observer-fixture-09.json')
s=s.replace('3300:ZR:150','3200:ZR:10,3450:ZR:10,3700:ZR:10')
s=s.replace("LARECOMP_SHOT_AT='2900,3100,3350,3700,4400'", "LARECOMP_SHOT_AT='2900,4100,4400'")
runner=P/'mailbox/run_za_rng_observation_15.py';runner.write_text(s)
spec=json.loads((P/'mailbox/za-rng-observation-run-spec-14.json').read_text())
spec.update(label='paldea-za-rng-observation-20261115-d',command=[r'C:\Games\Paldea\KarPur\python\python.exe',str(runner)],
            purpose='Hidden normal wild capture observation, at most3 ordinary short ZR attempts, no mid-throw screenshot stalls; readonly native calculation/predicate/RNG metadata')
(P/'mailbox/za-rng-observation-run-spec-15.json').write_text(json.dumps(spec,indent=2)+'\n')
print('prepared bounded normal attempts with no mid-throw screenshot stalls')
