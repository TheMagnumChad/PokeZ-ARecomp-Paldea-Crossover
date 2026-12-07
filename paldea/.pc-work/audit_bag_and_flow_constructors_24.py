"""Inspect exact normal inventory/constructor definitions without executing Lua or calling candidates."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
defs=json.loads((P/'reports/inventory-and-controller-definitions-23.json').read_text())['functions']
keys=[('Bag','FB01A9B29CD4CC6CB','Bag_AddItem'),('Bag','FE027A297CCA14276','Bag_SubItem'),('Bag','F547A7E84715631C6','Bag_GetNumItem'),('ExperienceControllerLead','new','ExperienceController_new'),('BagData','F9132B5D2B4A1DB98','BagData_GetSelectBagItemData')]
targets={}
for owner,method,role in keys:
    rows=[r for r in defs if r['class']==owner and r['method']==method];assert len(rows)==1 and rows[0]['instructions']<=128
    targets[role]=int(rows[0]['prototype'],16)
# Exact first constructor established by its own four subsequent class methods; a second adjacent new remains unowned.
targets['EvolutionFlow_new']=0x601174
source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
needle="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(needle)==1
source=source.replace(needle,'targets='+repr(targets)).replace('ncode<=96','ncode<=128').replace('private/exact-trainer-apply-lua-use-01.json','private/bag-and-flow-constructor-bodies-24.json')
runner=P/'mailbox/inspect_bag_and_flow_constructors_24.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
raw=json.loads((P/'private/bag-and-flow-constructor-bodies-24.json').read_text())
assert len(raw['functions'])==6 and all(f['body_decoded'] for f in raw['functions'])
(P/'reports/bag-and-flow-constructor-body-audit-24.json').write_text(json.dumps({'functions':6,'original_Lua_instructions_privately_decoded':sum(f['instruction_count'] for f in raw['functions']),'candidate_calls':0,'inventory_written':False,'raw_code_shared':False},indent=2)+'\n')
