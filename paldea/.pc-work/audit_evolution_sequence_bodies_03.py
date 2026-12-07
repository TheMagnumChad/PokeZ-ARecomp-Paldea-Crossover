"""Finish bounded private inspection of the six installed evolution definitions, including the 197-op target builder."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/map_evolution_static_assignments_02.py').read_text()
assert source.count('ncode<=96')==2
source=source.replace('ncode<=96','ncode<=256').replace('private/evolution-static-assignments-02.json','private/evolution-static-assignments-03.json')
runner=P/'mailbox/map_evolution_sequence_bodies_03.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
raw=json.loads((P/'private/evolution-static-assignments-03.json').read_text())
children=raw['selected_child_functions']
assert len(children)==6 and all(row['body_within_decode_limit'] for row in children)
report={'bounded_body_inspection_completed':True,'functions':6,'total_original_Lua_instructions_privately_decoded':sum(row['instruction_count'] for row in children),
        'game_or_candidate_functions_called':False,'raw_code_stays_private':True,'normal_sequence_binding_or_mutation_enabled':False}
(P/'reports/party-evolution-sequence-body-audit-03.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
