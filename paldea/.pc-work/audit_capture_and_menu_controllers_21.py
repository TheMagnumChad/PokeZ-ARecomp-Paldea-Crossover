"""Bound remaining short original coefficient dependencies and metadata for proven menu/evolution/experience controller leads."""
import json,runpy,sys
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114');sys.dont_write_bytecode=True
sys.path[:0]=[r'C:\Games\Paldea\KarPur\recomp',r'C:\Games\Paldea\KarPur\tools']
from module import Module
path=Path(r'D:\Games\PokeZA\Lumiose Online Release\extracted/exefs/main')
expected=json.loads((P/'reports/native-record-audit.json').read_text())['actual_build_id']
with path.open('rb') as f:header=f.read(256)
assert header[64:96].hex()==expected
m=Module('main',path,0,'c');ranges=dict(m.eh_frame_ranges());rows=[]
for role,entry in (('config_coefficient_tail',0xa13890),('owned_target_acquire',0xd1604c),('owned_target_release',0xd160bc)):
    end=ranges[entry];count=(end-entry)//4;calls=[];lines=[]
    if count<=256:
        for at in range(entry,end,4):
            ins=m.lift(at);target='' if ins.target is None else ' target='+(hex(ins.target) if isinstance(ins.target,int) else str(ins.target))
            lines.append(hex(at)+' '+ins.kind+target+': '+ins.code)
            if ins.kind=='bl':calls.append({'site':hex(at),'target':hex(ins.target),'callee_instructions':None if ins.target not in ranges else (ranges[ins.target]-ins.target)//4})
        (P/'private'/('za-capture-'+role+'-21.txt')).write_text('\n'.join(lines)+'\n')
    rows.append({'role':role,'entry':hex(entry),'end':hex(end),'instructions':count,'body_decoded':count<=256,'direct_calls':calls})
(P/'reports/za-capture-remaining-dependencies-21.json').write_text(json.dumps({'functions':rows,'native_calls':0,'raw_code_stays_private':True},indent=2)+'\n')
print(json.dumps({'functions':rows,'native_calls':0}),flush=True)
source=(P/'mailbox/map_party_class_definitions_03.py').read_text()
needle="classes={'C9A888D871C1FF42A':'PokeList','C895301D3BFE8494C':'PokeListUI','CA7B7EE572282ACBA':'PokeListData'}";assert source.count(needle)==1
source=source.replace(needle,"classes={'CF57B2FBAA0A23D7D':'ExperienceControllerLead','C2F32EE4ECA8A9B15':'XMenuMainState','C7EFDA1132A0C7ECC':'EvolutionFlowLead'}")
source=source.replace('reports/party-class-definitions-03.json','reports/experience-xmenu-evolution-flow-definitions-21.json')
runner=P/'mailbox/map_experience_xmenu_evolution_flow_21.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
