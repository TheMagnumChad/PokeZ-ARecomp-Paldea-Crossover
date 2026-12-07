"""Inspect only connected original Evolution unit lifecycle bodies and its own queued entry."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
defs=json.loads((P/'reports/party-context-and-flow-definitions-36.json').read_text())['functions']
keys=['S36ABE35664185BC4','F5C2684CFBEDC5172','F9EF8B08DA4FDA9E4','F28F69F356F8D4EE8','F7BAE0DFE22D3CEE0','FE94F3E13286232CF','F1C2AA00ADAC52EC5','FA844627A174ACC10']
targets={}
for key in keys:
    rows=[r for r in defs if r['class']=='EvolutionUnitFlow' and r['method']==key]
    assert len(rows)==1 and rows[0]['instructions']<=512
    targets['Evolution_'+key]=int(rows[0]['prototype'],16)
source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
needle="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(needle)==1
source=source.replace(needle,'targets='+repr(targets)).replace('ncode<=96','ncode<=512').replace('private/exact-trainer-apply-lua-use-01.json','private/native-evolution-unit-bodies-39.json')
runner=P/'mailbox/inspect_evolution_unit_39.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
raw=json.loads((P/'private/native-evolution-unit-bodies-39.json').read_text())
assert len(raw['functions'])==8 and all(f['body_decoded'] for f in raw['functions'])
report={'functions':8,'original_Lua_instructions_privately_decoded':sum(f['instruction_count'] for f in raw['functions']),'candidate_calls':0,'gameplay_enabled':False,'raw_code_shared':False}
(P/'reports/native-evolution-unit-audit-39.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
