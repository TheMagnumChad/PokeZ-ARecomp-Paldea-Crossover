"""Resolve the real installed RNG service entry during ordinary, aim-only native previews."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
assert json.loads((P/'reports/za-judge-rng-observer-fixture-58.json').read_text())['passed']
source=(P/'mailbox/run_za_rank_config_observation_25.py').read_text()
for old,new in {
    'za-rank-config-observation-25':'za-rng-service-entry-observation-59',
    'za-judge-profiler-observer-13':'za-judge-profiler-observer-58',
    'za-judge-rng-observer-fixture-13.json':'za-judge-rng-observer-fixture-58.json',
}.items():
    assert old in source;source=source.replace(old,new)
runner=P/'mailbox/run_private_rng_service_entry_observation_59.py'
runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
O=P/'private/za-rng-service-entry-observation-59'
events=[json.loads(line) for line in (O/'judge-events.jsonl').read_text().splitlines()]
bound=[e for e in events if e['event']=='native_rng_service_bound']
report_path=P/'reports/za-rng-service-entry-observation-59.json'
report=json.loads(report_path.read_text())
report.update(
    service_entry_resolved=len(bound)==1 and bound[0]['readonly_global_and_slot'] and int(bound[0]['entry'],16)>0,
    RNG_branch_or_state_ownership_proven=False,
    exact_entry_address_stays_private=True,
)
report['passed']=report['native']['exit_code']==0 and report['service_entry_resolved'] and report['original_252_file_save_and_selected_binaries_unchanged'] and report['private_native_travel_seed_unchanged']
report_path.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('native',)}),flush=True)
assert report['passed']
