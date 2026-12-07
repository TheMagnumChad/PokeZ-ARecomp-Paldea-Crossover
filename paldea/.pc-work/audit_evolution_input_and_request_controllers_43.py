"""Resolve the normal request/task/menu controller definitions and the exact unit-conversion child."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/map_party_class_definitions_03.py').read_text()
needle="classes={'C9A888D871C1FF42A':'PokeList','C895301D3BFE8494C':'PokeListUI','CA7B7EE572282ACBA':'PokeListData'}";assert source.count(needle)==1
source=source.replace(needle,"classes={'C61F1AB51A219817F':'EvolutionEventRequest','C1DB14DCC9D7634FA':'TaskFunc','C6F7A8CF2CB565DD3':'MenuStateBase','C53365E29EE318C44':'PartyCancelState','C2F32EE4ECA8A9B15':'XMenuMainState'}")
source=source.replace("r'[FS][0-9A-F]{16}'","r'(?:[FS][0-9A-F]{16}|new|super|__ctor__)'").replace('reports/party-class-definitions-03.json','reports/evolution-request-controller-definitions-43.json')
runner=P/'mailbox/map_evolution_request_controllers_43.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
needle="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(needle)==1
source=source.replace(needle,"targets={'Evolution_ConvertUnit':0x601eed,'Evolution_SetupCoroutine':0x60222c}").replace('ncode<=96','ncode<=512').replace('private/exact-trainer-apply-lua-use-01.json','private/evolution-converter-coroutine-children-43.json')
runner=P/'mailbox/inspect_evolution_converter_children_43.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
raw=json.loads((P/'private/evolution-converter-coroutine-children-43.json').read_text())
report={'functions':[{'role':f['role'],'instructions':f['instruction_count'],'body_decoded':f['body_decoded']} for f in raw['functions']],'candidate_calls':0,'raw_code_shared':False}
(P/'reports/evolution-converter-children-audit-43.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
