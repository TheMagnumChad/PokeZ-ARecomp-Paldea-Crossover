"""Bound one exact original shared ball routine and the short native Lua evolution-manager setup definitions."""
import json,runpy,sys
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114');sys.dont_write_bytecode=True
sys.path[:0]=[r'C:\Games\Paldea\KarPur\recomp',r'C:\Games\Paldea\KarPur\tools']
from module import Module
path=Path(r'D:\Games\PokeZA\Lumiose Online Release\extracted/exefs/main');base=0x7000000000
expected=json.loads((P/'reports/native-record-audit.json').read_text())['actual_build_id']
with path.open('rb') as f:header=f.read(256)
assert header[64:96].hex()==expected
m=Module('main',path,base,'c');ranges=dict(m.eh_frame_ranges());first=base+0xe33020;last=ranges[first]
assert last-first==223*4
lines=[];calls=[];indirect=[]
for at in range(first,last,4):
    ins=m.lift(at);target='' if ins.target is None else ' target='+(hex(ins.target-base) if isinstance(ins.target,int) else str(ins.target))
    lines.append(hex(at-base)+' '+ins.kind+target+': '+ins.code)
    if ins.kind=='bl':calls.append({'site':hex(at-base),'target':hex(ins.target-base),'callee_instructions':None if ins.target not in ranges else (ranges[ins.target]-ins.target)//4})
    if ins.kind in ('br','blr'):indirect.append({'site':hex(at-base),'kind':ins.kind})
(P/'private/za-native-ball-default-body-18.txt').write_text('\n'.join(lines)+'\n')
report={'entry':'0xe33020','end':'0xe3339c','instructions':223,'direct_calls':calls,'indirect_sites':indirect,
    'native_functions_called':0,'gameplay_enabled':False,'raw_code_stays_private':True}
(P/'reports/za-native-ball-default-dependencies-18.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
needle="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(needle)==1
targets={'EvolutionManager_GetInstance':0x6014d3,'EvolutionManager_Init':0x60152f,'EvolutionManager_Setup':0x601a8f,
    'EvolutionManager_PreUpdate':0x601b54,'EvolutionManager_Clear':0x601bba}
source=source.replace(needle,'targets='+repr(targets))
source=source.replace('private/exact-trainer-apply-lua-use-01.json','private/evolution-manager-init-bodies-18.json')
runner=P/'mailbox/inspect_evolution_manager_init_18.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
