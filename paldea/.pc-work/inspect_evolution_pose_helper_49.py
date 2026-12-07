"""Read the one original argument-to-SRT helper before accepting its native input type."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
needle="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(needle)==1
source=source.replace(needle,"targets={'Evolution_player_pose_helper':0x3d9ac8}").replace('private/exact-trainer-apply-lua-use-01.json','private/evolution-player-pose-helper-49.json')
runner=P/'mailbox/inspect_player_evolution_pose_49.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
raw=json.loads((P/'private/evolution-player-pose-helper-49.json').read_text())
assert len(raw['functions'])==1 and raw['functions'][0]['body_decoded']
print(json.dumps({'functions':1,'instructions':raw['functions'][0]['instruction_count'],'candidate_calls':0,'raw_code_shared':False}),flush=True)
