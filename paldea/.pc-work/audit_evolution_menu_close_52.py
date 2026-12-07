"""Inspect only the three callees of the normal menu-close entry, before binding it."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
defs=json.loads((P/'reports/evolution-request-controller-definitions-43.json').read_text())['functions']
targets={}
for key in ('F50C069AD396767A3','FEF9E85574E947947','F0B631253D6A93B25'):
    rows=[r for r in defs if r['class']=='XMenuMainState' and r['method']==key]
    assert len(rows)==1 and rows[0]['instructions']<=64
    targets['XMenuClose_'+key]=int(rows[0]['prototype'],16)
source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
needle="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(needle)==1
source=source.replace(needle,'targets='+repr(targets)).replace('private/exact-trainer-apply-lua-use-01.json','private/evolution-menu-close-bodies-52.json')
runner=P/'mailbox/inspect_evolution_menu_close_52.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
raw=json.loads((P/'private/evolution-menu-close-bodies-52.json').read_text())
assert all(f['body_decoded'] for f in raw['functions'])
report={'functions':len(raw['functions']),'original_Lua_instructions_privately_decoded':sum(f['instruction_count'] for f in raw['functions']),'candidate_calls':0}
(P/'reports/evolution-menu-close-audit-52.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
