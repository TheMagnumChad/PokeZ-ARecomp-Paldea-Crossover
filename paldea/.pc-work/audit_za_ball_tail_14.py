"""Resolve the original ball coefficient's exact external tail before admitting another native function."""
import json,sys,time
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114');sys.dont_write_bytecode=True
sys.path[:0]=[r'C:\Games\Paldea\KarPur\recomp',r'C:\Games\Paldea\KarPur\tools']
from module import Module
path=Path(r'D:\Games\PokeZA\Lumiose Online Release\extracted/exefs/main');base=0x7000000000
expected=json.loads((P/'reports/native-record-audit.json').read_text())['actual_build_id']
with path.open('rb') as f:header=f.read(256)
assert header[64:96].hex()==expected
started=time.monotonic();m=Module('main',path,base,'c');ranges=dict(m.eh_frame_ranges())
first=base+0x9b8e60;end=ranges[first];external=[]
for at in range(first,end,4):
    ins=m.lift(at)
    if ins.kind in ('b','bcond') and not first<=ins.target<end:
        external.append({'site':hex(at-base),'kind':ins.kind,'target':hex(ins.target-base),'target_is_function_entry':ins.target in ranges})
rows=[];entry=base+0x9b94b4;seen=set()
for index in range(4):
    assert entry not in seen and entry in ranges;seen.add(entry)
    last=ranges[entry];count=(last-entry)//4
    row={'entry':hex(entry-base),'end':hex(last-base),'instructions':count,'body_decoded':count<=16}
    if count>16:rows.append(row);break
    instructions=[m.lift(at) for at in range(entry,last,4)]
    (P/'private'/('za-ball-default-tail-'+str(index)+'-14.txt')).write_text('\n'.join(hex(entry+i*4-base)+' '+ins.kind+' target='+str(ins.target)+': '+ins.code for i,ins in enumerate(instructions))+'\n')
    if count==1 and instructions[0].kind=='b':
        entry=instructions[0].target;row['exact_tail_target']=hex(entry-base);rows.append(row)
    else:rows.append(row);break
report={'exact_external_branch_metadata':external,'default_tail_chain':rows,'native_game_or_function_calls':0,
        'raw_bodies_stay_local':True,'elapsed_seconds':round(time.monotonic()-started,3)}
(P/'reports/za-native-ball-tail-audit-14.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
