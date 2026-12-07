"""Inspect nine exact normal item/experience/evolution definitions and resolve three exact context-menu method owners."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
definitions=json.loads((P/'reports/evolution-menu-flow-class-definitions-17.json').read_text())['functions']
roles={'SA18A87F4CADD355A':'Evolution_CreateBootParam','F46013EC08BDF7153':'EvolveItem_Entry','FEB6685558281F194':'EvolveItem_Update',
    'FFA24B91B5B4DC611':'EvolveItem_Cancel','F37166085A25C5DD8':'ExpItem_UpdateUseItem','FC2F610DEDB1E88C9':'ExpItem_IsExpCandy',
    'FB8485F287C36A503':'ExpItem_CalcExp','F402116879C29F773':'EvolveItem_UpdateStateFunc','F433621C9906B4227':'ExpItem_SetTargetParam'}
targets={}
for key,role in roles.items():
    rows=[r for r in definitions if r['method']==key and (r['class']=='EvolutionManager' if role.startswith('Evolution_') else r['class']==('BagUIUseEvolveItemState' if role.startswith('EvolveItem_') else 'BagUIUseExpAmeState'))]
    assert len(rows)==1,(key,rows);assert rows[0]['instructions']<=512
    targets[role]=int(rows[0]['prototype'],16)
combined=[]
for label,items in (('small',{k:v for k,v in targets.items() if k not in ('EvolveItem_UpdateStateFunc','ExpItem_SetTargetParam')}),
                    ('application',{k:v for k,v in targets.items() if k in ('EvolveItem_UpdateStateFunc','ExpItem_SetTargetParam')})):
    source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
    needle="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(needle)==1
    source=source.replace(needle,'targets='+repr(items)).replace('ncode<=96','ncode<=512')
    target_file='private/evolution-item-context-'+label+'-bodies-19.json'
    source=source.replace('private/exact-trainer-apply-lua-use-01.json',target_file)
    runner=P/'mailbox'/('inspect_evolution_item_'+label+'_19.py');runner.write_text(source)
    runpy.run_path(str(runner),run_name='__main__')
    combined.extend(json.loads((P/target_file).read_text())['functions'])
assert len(combined)==9 and sum(row['instruction_count'] for row in combined)==851
(P/'private/evolution-item-context-bodies-19.json').write_text(json.dumps({'private_only':True,'functions':combined,'Lua_executed':False,'code_shared':False},indent=2)+'\n')
(P/'reports/evolution-item-context-body-audit-19.json').write_text(json.dumps({'functions':9,'original_Lua_instructions_privately_decoded':851,'candidate_calls':0,'gameplay_enabled':False},indent=2)+'\n')
source=(P/'mailbox/map_party_class_definitions_03.py').read_text()
needle="classes={'C9A888D871C1FF42A':'PokeList','C895301D3BFE8494C':'PokeListUI','CA7B7EE572282ACBA':'PokeListData'}";assert source.count(needle)==1
source=source.replace(needle,"classes={s:s for s in ('FBB77F540619ED096','FA9DBA00F189C7AB7','F026587D6F2A11178')}")
needle="assert c.at==root['constant_area_end']";assert source.count(needle)==1
source=source.replace(needle,needle+"\nclasses={s:s for s in constants if s and re.fullmatch(r'C[0-9A-F]{16}',s)}")
needle="if name is None or not re.fullmatch(r'[FS][0-9A-F]{16}',name):continue";assert source.count(needle)==1
source=source.replace(needle,"if name not in ('FBB77F540619ED096','FA9DBA00F189C7AB7','F026587D6F2A11178'):continue")
source=source.replace('assert len(rows)<192','assert len(rows)<32')
needle="'class_counts':{name:sum(r['class']==name for r in rows) for name in classes.values()},";assert source.count(needle)==1
source=source.replace(needle,"'class_counts':{name:sum(r['class']==name for r in rows) for name in sorted(set(r['class'] for r in rows))},")
source=source.replace('reports/party-class-definitions-03.json','reports/context-menu-owner-definitions-19.json')
runner=P/'mailbox/map_context_menu_owner_definitions_19.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
