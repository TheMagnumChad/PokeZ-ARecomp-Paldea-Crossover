"""Bounded metadata-only definitions for the actual party superclass, normal evolution manager and ordinary item flows."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/map_party_class_definitions_03.py').read_text()
needle="classes={'C9A888D871C1FF42A':'PokeList','C895301D3BFE8494C':'PokeListUI','CA7B7EE572282ACBA':'PokeListData'}";assert source.count(needle)==1
source=source.replace(needle,"classes={'C3C7D6227912AFE27':'PokeListBase','C705C400C55BC0C7F':'EvolutionManager','C81B094617397C003':'BagUIUseEvolveItemState','CF16C6D03B33A9E7D':'BagUIUseExpAmeState'}")
source=source.replace('reports/party-class-definitions-03.json','reports/evolution-menu-flow-class-definitions-17.json')
runner=P/'mailbox/map_evolution_menu_flows_definitions_17.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
