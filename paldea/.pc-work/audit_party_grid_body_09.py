"""Bounded local-only inspection of the five-instruction party grid getter."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
needle="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(needle)==1
source=source.replace(needle,"targets={'GetGridPanel':0xa7e0f3}")
source=source.replace('private/exact-trainer-apply-lua-use-01.json','private/party-grid-getter-body-09.json')
runner=P/'mailbox/inspect_party_grid_body_09.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
private=json.loads((P/'private/party-grid-getter-body-09.json').read_text())
report={'bounded_body_inspection_completed':True,'functions':[{k:r[k] for k in ('role','start','parameters','instruction_count','body_decoded')} for r in private['functions']],
    'candidate_calls':0,'gameplay_mutation_enabled':False,'raw_code_stays_private':True}
(P/'reports/party-grid-getter-body-audit-09.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
