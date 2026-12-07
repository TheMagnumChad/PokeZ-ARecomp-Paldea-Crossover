"""Carry the passing twelve-function native capture/data unit into the already proved short-scope Violet Lua route."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
assert json.loads((P/'reports/native-za-capture-personal-isolated-replay-06.json').read_text())['passed']
events=[json.loads(s) for s in (P/'private/za-typed-observation-16/judge-events.jsonl').read_text().splitlines()]
records=[]
for begin in (row for row in events if row['event']=='judge_enter'):
    group=[row for row in events if row.get('sequence')==begin['sequence']]
    records.append({'begin':begin,'value':next(row for row in group if row['event']=='capture_value_return'),
                    'result':next(row for row in group if row['event']=='judge_result')})
assert len(records)==5
observations=P/'private/personal-capture-observed-cases-07.json';assert not observations.exists()
observations.write_text(json.dumps(records,indent=2)+'\n')
source=Path(__file__).with_name('prepare_build_native_capture_lua_replay_04.py').read_text()
for old,new in {
    'private/native-capture-lua-runtime-04':'private/native-capture-personal-lua-runtime-07',
    'private/native-capture-lua-profile-04':'private/native-capture-personal-lua-profile-07',
    'private/native-za-capture-math-replay-02':'private/native-za-capture-personal-replay-06',
    'private/native-za-judge-replay-01/local-observed-cases.json':'private/personal-capture-observed-cases-07.json',
    "'functions':8,'original_instructions':406":"'functions':12,'original_instructions':519",
    'original_functions=8 original_instructions=406':'original_functions=12 original_instructions=519',
    "'native_original_functions_linked':8":"'native_original_functions_linked':12",
    'native-capture-lua-preparation-build-04.json':'native-capture-personal-lua-preparation-build-07.json'}.items():
    assert old in source,old
    source=source.replace(old,new)
source=source.replace("'item_and_personal_class_fixtures':True", "'item_classification_from_native_observation':True,'personal_store_is_bounded_reconstructed_data':True,'generic_native_database_port_complete':False")
runner=P/'mailbox/prepare_build_native_capture_personal_lua_07.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
