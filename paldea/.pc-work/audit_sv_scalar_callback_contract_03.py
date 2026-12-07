"""Bounded local installed-Lua native C-call audit correlated with the read-only own-bootstrap observation."""
import json,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
sys.path[:0]=[r'C:\Games\Paldea\KarPur\recomp',r'C:\Games\Paldea\KarPur\tools']
from module import Module
nso=Path(r'C:\Games\Paldea\KarPur\game\extracted\update\exefs\main')
expected=json.loads((P/'reports/lua-wrapper-audit.json').read_text())['build_id']
with nso.open('rb') as f: header=f.read(256)
assert header[64:96].hex()==expected
native=Module('main',nso,0,'c');ranges=dict(native.eh_frame_ranges())
log=(P/'private/scalar-abi-observation-02/game.log').read_text(errors='replace')
line=next(s for s in log.splitlines() if 'scalar ABI PRIVATE: results=' in s)
fields=dict(re.findall(r'(\w+)=(0x[0-9a-f]+|\d+)',line))
placeholder=int(fields['abs_entry'],0)-0x7000000000
assert placeholder==0x4cc60
entries=[0x278b0,placeholder,0xb5d960]
rows=[]
for entry in entries:
    assert entry in ranges
    end=ranges[entry];assert (end-entry)//4<=512
    lines=[];calls=[]
    for at in range(entry,end,4):
        ins=native.lift(at)
        target='' if ins.target is None else ' target='+(hex(ins.target) if isinstance(ins.target,int) else str(ins.target))
        lines.append(hex(at)+' word='+hex(int(native.word(at)))+' '+ins.kind+target+': '+ins.code)
        if ins.kind=='bl': calls.append({'site':hex(at),'target':hex(ins.target),'instructions':None if ins.target not in ranges else (ranges[ins.target]-ins.target)//4})
    (P/'private'/('sv-scalar-contract-native-'+hex(entry)+'.txt')).write_text('\n'.join(lines)+'\n')
    rows.append({'entry':hex(entry),'end':hex(end),'instructions':(end-entry)//4,'direct_calls':calls})
assert int(native.word(0x27ad8))==0x52800048 and int(native.word(0x27ae4))==0x79007ec8
report={'bounded_static_inspection_completed':True,'original_function_or_game_called':False,
        'observed_placeholder_has_exact_FDE':True,'observed_placeholder_tag_is_light_C':int(fields['placeholder_tag'])==0x16,
        'observed_control_array_matches':fields['controls']=='1','observed_initializer_and_table_tags_match':int(fields['init_tag'])==0x46 and int(fields['box_tag'])==0x45,
        'literal_C_status_2_stored_as_u16_at_62':True,'native_roots':rows,
        'installed_contract_promoted_to_verified':False}
(P/'reports/sv-lua-scalar-native-contract-audit-03.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
