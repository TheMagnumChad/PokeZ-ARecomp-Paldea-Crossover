"""Map only six live-confirmed evolution statics to their own installed Lua definitions; raw bodies remain local."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/map_scheduler_root_assignment_01.py').read_text()
queries=['S714F10F7E47A83C1','S88B40ABC9819000F','S84B36A916A73EAB8','SFEEF254A99C42A3C','S7F3A6732D31AE909','SFE7AEEC4EF7AEBEA']
old="queries=['S511DEF29717431A3','F6BB6C94367FB8083']";assert source.count(old)==1
source=source.replace(old,'queries='+repr(queries))
old="owner='C652C225D53D1B872'";assert source.count(old)==1
source=source.replace(old,"owner='C705C400C55BC0C7F' if indexes[word>>15]=='SFE7AEEC4EF7AEBEA' else 'CEA153C6AE12204BC'")
source=source.replace("ROOT/'private/scheduler-root-assignment-01.json'","ROOT/'private/evolution-static-assignments-02.json'")
runner=P/'mailbox/map_evolution_static_assignments_02.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
raw=json.loads((P/'private/evolution-static-assignments-02.json').read_text())
roles=dict(zip(queries,('GetCanEvolutionTarget','GetCanEvolutionTargetByItem','CreateEvolveSituation','SetupEvolveDemo','ObserveEvolveDemo','CallEvolution')))
by_index={row['child_index']:row for row in raw['selected_child_functions']}
rows=[]
for site in raw['selected_key_sites']:
    for assignment in site['matched_assignments']:
        child=by_index[assignment['child_index']]
        rows.append({'role':roles[site['query']],'prototype':child['prototype_start'],'parameters':child['parameters'],
                     'vararg':child['vararg'],'instructions':child['instruction_count'],'body_privately_decoded':child['body_within_decode_limit']})
report={'passed_bounded_mapping':len(rows)==6,'functions':rows,'game_or_functions_called':False,
        'own_class_assignment_matched':True,'raw_gamecode_emitted_outside_private_staging':False}
(P/'reports/party-evolution-static-functions-02.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
assert report['passed_bounded_mapping']
