"""Inspect connected event lifecycle functions before any native queue admission."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
defs=json.loads((P/'reports/evolution-request-controller-definitions-43.json').read_text())['functions']
targets={}
for key in ('FC0150FC2959FFA71','FC6E6E25192704879','FC8B99583037CF2C8'):
    rows=[r for r in defs if r['class']=='EvolutionEventRequest' and r['method']==key];assert len(rows)==1 and rows[0]['instructions']<=256
    targets['EvolutionEvent_'+key]=int(rows[0]['prototype'],16)
source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
needle="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(needle)==1
source=source.replace(needle,'targets='+repr(targets)).replace('ncode<=96','ncode<=256').replace('private/exact-trainer-apply-lua-use-01.json','private/evolution-event-lifecycle-bodies-50.json')
runner=P/'mailbox/inspect_evolution_event_lifecycle_50.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
raw=json.loads((P/'private/evolution-event-lifecycle-bodies-50.json').read_text())
assert all(f['body_decoded'] for f in raw['functions'])
report={'functions':len(raw['functions']),'original_Lua_instructions_privately_decoded':sum(f['instruction_count'] for f in raw['functions']),'candidate_calls':0,'native_event_admitted':False}
(P/'reports/evolution-event-lifecycle-audit-50.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
