"""Read eight connected normal UI/result/constructor bodies, without invoking any candidate."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
defs=json.loads((P/'reports/party-context-and-flow-definitions-36.json').read_text())['functions']
keys=[('ContextMenuBridge','S44577E0D8E8F3819','SystemUi_ClearContextMenuItem'),('ContextMenuBridge','S56418036C3B7BCD7','SystemUi_AddContextMenuItem'),('ContextMenuBridge','S4FAFEA784668D159','SystemUi_StartContextMenu'),('ContextMenuBridge','S036FE38553339EEE','SystemUi_GetResultContextMenu'),('PartyContextState','F46013EC08BDF7153','PartyContext_Entry'),('PartyContextState','FEB6685558281F194','PartyContext_Update'),('ExperienceControllerLead','super','Experience_Constructor'),('EvolutionUnitFlow','super','Evolution_Constructor')]
targets={}
for owner,key,role in keys:
    rows=[r for r in defs if r['class']==owner and r['method']==key]
    assert len(rows)==1 and rows[0]['instructions']<=512,(owner,key,rows)
    targets[role]=int(rows[0]['prototype'],16)
source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
needle="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(needle)==1
source=source.replace(needle,'targets='+repr(targets)).replace('ncode<=96','ncode<=512').replace('private/exact-trainer-apply-lua-use-01.json','private/context-dispatch-evolution-constructor-bodies-38.json')
runner=P/'mailbox/inspect_context_dispatch_evolution_38.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
raw=json.loads((P/'private/context-dispatch-evolution-constructor-bodies-38.json').read_text())
assert len(raw['functions'])==8 and all(f['body_decoded'] for f in raw['functions'])
report={'functions':8,'original_Lua_instructions_privately_decoded':sum(f['instruction_count'] for f in raw['functions']),'candidate_calls':0,'UI_or_evolution_mutation_enabled':False,'raw_code_shared':False}
(P/'reports/context-dispatch-evolution-constructor-audit-38.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
