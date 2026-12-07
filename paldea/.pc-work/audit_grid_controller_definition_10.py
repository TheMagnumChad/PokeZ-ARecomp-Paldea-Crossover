"""Resolve just the already observed grid getter's Lua definition; keep every decoded body local."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=Path(__file__).with_name('map_party_class_definitions_03.py').read_text() if Path(__file__).with_name('map_party_class_definitions_03.py').is_file() else (P/'mailbox/map_party_class_definitions_03.py').read_text()
needle="classes={'C9A888D871C1FF42A':'PokeList','C895301D3BFE8494C':'PokeListUI','CA7B7EE572282ACBA':'PokeListData'}"
assert source.count(needle)==1
source=source.replace(needle,"classes={'FE0EF7358F88CA776':'GridGetterLead'}")
needle="assert c.at==root['constant_area_end']";assert source.count(needle)==1
source=source.replace(needle,needle+"\nclasses={s:s for s in constants if s and re.fullmatch(r'C[0-9A-F]{16}',s)}")
needle="if name is None or not re.fullmatch(r'[FS][0-9A-F]{16}',name):continue";assert source.count(needle)==1
source=source.replace(needle,"if name!='FE0EF7358F88CA776':continue")
source=source.replace('assert len(rows)<192','assert len(rows)<16')
needle="'class_counts':{name:sum(r['class']==name for r in rows) for name in classes.values()},";assert source.count(needle)==1
source=source.replace(needle,"'class_counts':{name:sum(r['class']==name for r in rows) for name in sorted(set(r['class'] for r in rows))},")
source=source.replace('reports/party-class-definitions-03.json','reports/grid-controller-definitions-10.json')
runner=P/'mailbox/map_grid_controller_definition_10.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
report=json.loads((P/'reports/grid-controller-definitions-10.json').read_text())
rows=report['functions'];assert 1<=len(rows)<=8
targets={r['class']+'_GetGridPanel':int(r['prototype'],16) for r in rows if r['instructions']<=96}
assert targets and len(targets)==len(rows)
source=(P/'mailbox/inspect_trainer_apply_lua_use_01.py').read_text()
needle="targets={'existing_trainer_apply_lua_use':7244599}";assert source.count(needle)==1
source=source.replace(needle,'targets='+repr(targets))
source=source.replace('private/exact-trainer-apply-lua-use-01.json','private/grid-controller-getter-bodies-10.json')
runner=P/'mailbox/inspect_grid_controller_bodies_10.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
