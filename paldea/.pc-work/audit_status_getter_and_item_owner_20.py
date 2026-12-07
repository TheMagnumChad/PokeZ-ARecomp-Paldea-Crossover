"""Resolve the exact target status getter through the verified vtable, and the actual inherited ordinary-item apply owner."""
import json,runpy,sys
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114');sys.dont_write_bytecode=True
sys.path[:0]=[r'C:\Games\Paldea\KarPur\recomp',r'C:\Games\Paldea\KarPur\tools']
from module import Module
path=Path(r'D:\Games\PokeZA\Lumiose Online Release\extracted/exefs/main')
expected=json.loads((P/'reports/native-record-audit.json').read_text())['actual_build_id']
with path.open('rb') as f:header=f.read(256)
assert header[64:96].hex()==expected
m=Module('main',path,0,'c');ranges=dict(m.eh_frame_ranges())
rel={off:add for off,kind,symbol,add in m.nso.relocs if kind==1027}
required={0x68:0xe33538,0x70:0xe33540,0x78:0xe33548,0x80:0xe33550,0xd0:0xe33520,0xd8:0xe33694,0xe0:0xe3369c}
tables=[cell-0xd0 for cell,fn in rel.items() if fn==0xe33520 and all(rel.get(cell-0xd0+slot)==entry for slot,entry in required.items())]
assert 1<=len(tables)<=4,tables
entries=sorted({rel[table+0x98] for table in tables});assert 1<=len(entries)<=4
functions=[]
for entry in entries:
    end=ranges[entry];count=(end-entry)//4
    if count<=16:
        lines=[]
        for at in range(entry,end,4):
            ins=m.lift(at);lines.append(hex(at)+' '+ins.kind+': '+ins.code)
        (P/'private'/('za-target-status-getter-'+hex(entry)+'-20.txt')).write_text('\n'.join(lines)+'\n')
    functions.append({'entry':hex(entry),'end':hex(end),'instructions':count,'body_decoded':count<=16})
report={'vtables_match_all_seven_original_methods':len(tables),'unique_target_status_function':len(entries)==1,
        'target_virtual_slot':'0x98','functions':functions,'native_functions_called':0,'raw_body_stays_local':True}
(P/'reports/za-target-status-getter-audit-20.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
source=(P/'mailbox/map_party_class_definitions_03.py').read_text()
needle="classes={'C9A888D871C1FF42A':'PokeList','C895301D3BFE8494C':'PokeListUI','CA7B7EE572282ACBA':'PokeListData'}";assert source.count(needle)==1
source=source.replace(needle,"classes={'FB5BCC3EF746A2B49':'OrdinaryItemApplyLead'}")
needle="assert c.at==root['constant_area_end']";assert source.count(needle)==1
source=source.replace(needle,needle+"\nclasses={s:s for s in constants if s and re.fullmatch(r'C[0-9A-F]{16}',s)}")
needle="if name is None or not re.fullmatch(r'[FS][0-9A-F]{16}',name):continue";assert source.count(needle)==1
source=source.replace(needle,"if name!='FB5BCC3EF746A2B49':continue")
source=source.replace('assert len(rows)<192','assert len(rows)<16')
needle="'class_counts':{name:sum(r['class']==name for r in rows) for name in classes.values()},";assert source.count(needle)==1
source=source.replace(needle,"'class_counts':{name:sum(r['class']==name for r in rows) for name in sorted(set(r['class'] for r in rows))},")
source=source.replace('reports/party-class-definitions-03.json','reports/ordinary-item-apply-owner-definitions-20.json')
runner=P/'mailbox/map_ordinary_item_apply_owner_20.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
