"""Inspect the exact normal event admission/generation and coroutine helpers; call no candidate."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
defs=json.loads((P/'reports/evolution-request-controller-definitions-43.json').read_text())['functions']
keys=[('EvolutionEventRequest','SFCE091807173F6E9','EvolutionEvent_Call'),('EvolutionEventRequest','S1E7843D673386283','EvolutionEvent_GenerateBase'),('EvolutionEventRequest','SDB28392EA7F35C21','EvolutionEvent_GenerateExpItem'),('EvolutionEventRequest','S2D070BF59226CD7A','EvolutionEvent_GenerateEvolveItem'),('EvolutionEventRequest','SD778D0D8C8AE7BB3','EvolutionEvent_GenerateBattle'),('TaskFunc','S760DAE4C5371A78E','Coroutine_yield'),('XMenuMainState','FF068084469E95753','XMenu_CloseMenuForButton')]
targets={}
for owner,key,role in keys:
    rows=[r for r in defs if r['class']==owner and r['method']==key]
    assert len(rows)==1 and rows[0]['instructions']<=128
    targets[role]=int(rows[0]['prototype'],16)
targets['Coroutine_constructor']=0x279c00
source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
needle="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(needle)==1
source=source.replace(needle,'targets='+repr(targets)).replace('ncode<=96','ncode<=128').replace('private/exact-trainer-apply-lua-use-01.json','private/evolution-event-request-bodies-46.json')
runner=P/'mailbox/inspect_evolution_event_request_46.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
raw=json.loads((P/'private/evolution-event-request-bodies-46.json').read_text())
assert len(raw['functions'])==8 and all(f['body_decoded'] for f in raw['functions'])
report={'functions':8,'original_Lua_instructions_privately_decoded':sum(f['instruction_count'] for f in raw['functions']),'candidate_calls':0,'event_admission_or_effects_enabled':False,'raw_code_shared':False}
(P/'reports/evolution-event-request-body-audit-46.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
