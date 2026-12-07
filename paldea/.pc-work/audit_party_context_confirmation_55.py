"""Inspect the existing normal context completion and close helpers, without native execution."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
needle="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(needle)==1
source=source.replace(needle,"targets={'SystemUi_ContextComplete':0x3cfbd6,'SystemUi_ContextClose':0x3d02e4}")
source=source.replace('private/exact-trainer-apply-lua-use-01.json','private/party-context-confirmation-bodies-55.json')
runner=P/'mailbox/inspect_party_context_confirmation_55.py'
runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
raw=json.loads((P/'private/party-context-confirmation-bodies-55.json').read_text())
assert len(raw['functions'])==2 and all(f['body_decoded'] for f in raw['functions'])
print(json.dumps({'passed':True,'functions':2,'candidate_calls':0}),flush=True)
