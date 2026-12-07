"""Add only private RNG service entry metadata to the frozen, transparency-tested observer."""
import hashlib,json,re,runpy,shutil
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
old=P/'private/za-judge-profiler-observer-13'
proof=json.loads((P/'reports/za-judge-rng-observer-fixture-13.json').read_text())
assert proof['passed']
source_dir=P/'mailbox/rng-service-entry-source-58'
assert not source_dir.exists();source_dir.mkdir()
for name in ('observer.c','fixture_game.c','fixture_host.c','observer_abi.h'):
    data=(old/name).read_bytes()
    if name in proof['source_sha256']:
        assert hashlib.sha256(data).hexdigest()==proof['source_sha256'][name]
    (source_dir/name).write_bytes(data)
source=(source_dir/'observer.c').read_text()
needle=r'''fputs("{\"event\":\"native_rng_service_bound\",\"readonly_global_and_slot\":true}\n",trace);fflush(trace);'''
replacement=r'''fprintf(trace,"{\"event\":\"native_rng_service_bound\",\"readonly_global_and_slot\":true,\"entry\":\"0x%llx\"}\n",(unsigned long long)entry);fflush(trace);'''
assert source.count(needle)==1
(source_dir/'observer.c').write_text(source.replace(needle,replacement))
build=Path(__file__).parent.joinpath('za_rng_observer_build_test_13.py').read_text()
build=build.replace('za-judge-profiler-observer-13','za-judge-profiler-observer-58')
build=build.replace('za-judge-rng-observer-fixture-13.json','za-judge-rng-observer-fixture-58.json')
needle="SOURCE=Path(r'C:\\Users\\sjbel\\OneDrive\\Documents\\ChatGPT\\Pokemon Legends Paldea\\.pc-work\\za_rng_observer')"
assert build.count(needle)==1
build=build.replace(needle,'SOURCE=Path('+repr(str(source_dir))+')')
runner=P/'mailbox/build_rng_service_entry_observer_58.py'
runner.write_text(build);runpy.run_path(str(runner),run_name='__main__')
events=[json.loads(line) for line in (P/'private/za-judge-profiler-observer-58/fixture-observer.jsonl').read_text().splitlines()]
bound=[e for e in events if e['event']=='native_rng_service_bound']
assert len(bound)==1 and bound[0]['readonly_global_and_slot']
assert re.fullmatch(r'0x[0-9a-f]+',bound[0]['entry']) and int(bound[0]['entry'],16)>0
report_path=P/'reports/za-judge-rng-observer-fixture-58.json'
report=json.loads(report_path.read_text())
report.update(service_entry_metadata_controls=3,observed_original_service_or_RNG_authority=False)
report_path.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':True,'private_service_entry_metadata_controls':3,'native_game_started':False}),flush=True)
