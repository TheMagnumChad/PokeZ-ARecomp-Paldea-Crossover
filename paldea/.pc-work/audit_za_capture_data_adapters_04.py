"""Inspect only the personal-rate constructor/getter and two observed-target coefficient predicate slots."""
import json,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
sys.path[:0]=[r'C:\Games\Paldea\KarPur\recomp',r'C:\Games\Paldea\KarPur\tools']
from module import Module
nso=Path(r'D:\Games\PokeZA\Lumiose Online Release\extracted\exefs\main')
expected=json.loads((P/'reports/native-record-audit.json').read_text())['actual_build_id']
with nso.open('rb') as f:header=f.read(256)
assert header[64:96].hex()==expected
tick=time.monotonic();native=Module('main',nso,0,'c');ranges=dict(native.eh_frame_ranges())
relocs={off:add for off,kind,symbol,add in native.nso.relocs if kind==1027}
tables=[off-0xd0 for off,target in relocs.items() if target==0xe33520]
slots={hex(slot):sorted({relocs[t+slot] for t in tables if t+slot in relocs}) for slot in (0xd8,0xe0)}
roots=[('personal-construct',0xe3bbe0),('personal-rate-getter',0xe3bef8),('personal-record-backend',0xe366b0)]
roots += [('target-predicate-'+slot,targets[0]) for slot,targets in slots.items() if len(targets)==1]
assert len(roots)<=5
rows=[]
for role,start in roots:
    assert start in ranges
    end=ranges[start];assert 0<(end-start)//4<=96
    lines=[];calls=[];indirect=0;pc_refs=0
    for at in range(start,end,4):
        ins=native.lift(at);word=int(native.word(at))
        target='' if ins.target is None else ' target='+(hex(ins.target) if isinstance(ins.target,int) else str(ins.target))
        lines.append(hex(at)+' word='+hex(word)+' '+ins.kind+target+': '+ins.code)
        if ins.kind=='bl':calls.append({'site':hex(at),'target':hex(ins.target),'instructions':None if ins.target not in ranges else (ranges[ins.target]-ins.target)//4})
        if ins.kind=='blr':indirect+=1
        if word&0x1f000000==0x10000000 or word&0x3b000000==0x18000000:pc_refs+=1
    (P/'private'/('za-capture-data-'+role+'-inspection-04.txt')).write_text('\n'.join(lines)+'\n')
    rows.append({'role':role,'entry':hex(start),'instructions':(end-start)//4,'direct_calls':calls,'indirect_sites':indirect,'PC_relative_sites':pc_refs})
report={'passed_bounded_static_inspection':True,'native_game_or_functions_called':False,'selected_roots':rows,
    'predicate_slots_agree_across_two_static_tables':all(len(v)==1 for v in slots.values()),
    'slots':{k:[hex(x) for x in v] for k,v in slots.items()},'elapsed_seconds':round(time.monotonic()-tick,3)}
(P/'reports/za-capture-data-adapter-audit-04.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
