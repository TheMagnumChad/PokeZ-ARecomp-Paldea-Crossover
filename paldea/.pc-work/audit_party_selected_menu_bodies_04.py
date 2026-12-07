"""Private bounded body inspection of exact party selection, setup/update/loss and UI completion definitions."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
old="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(old)==1
targets={'GetInstance':0xa7b4a1,'GetSelectedIndex':0xa7b533,'Setup':0xa7b57e,'PreUpdate':0xa7bb98,
         'Destroy':0xa7be1d,'StartFlow':0xa7bee8,'UI_IsOpenEnd':0xa80981,'UI_IsClose':0xa80a8d}
source=source.replace(old,'targets='+repr(targets))
source=source.replace('ncode<=96','ncode<=256')
source=source.replace('private/exact-trainer-apply-lua-use-01.json','private/party-selected-menu-bodies-04.json')
runner=P/'mailbox/inspect_party_selected_menu_bodies_04.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
private=json.loads((P/'private/party-selected-menu-bodies-04.json').read_text())
report={'bounded_body_inspection_completed':True,'functions':[{k:r[k] for k in ('role','start','parameters','instruction_count','body_decoded')} for r in private['functions']],
        'original_Lua_instructions_privately_decoded':sum(r['instruction_count'] for r in private['functions']),
        'candidate_calls':0,'gameplay_mutation_enabled':False,'raw_code_stays_private':True}
(P/'reports/party-selected-menu-body-audit-04.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
