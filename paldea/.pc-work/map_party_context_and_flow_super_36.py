"""Resolve exact context-result and queue-unit definitions, including the generated super constructor functions."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/map_party_class_definitions_03.py').read_text()
needle="classes={'C9A888D871C1FF42A':'PokeList','C895301D3BFE8494C':'PokeListUI','CA7B7EE572282ACBA':'PokeListData'}"
assert source.count(needle)==1
source=source.replace(needle,"classes={'CF1D9D619D324F233':'ContextMenuBridge','C067D2139ADAAA180':'PartyContextState','C8B32D488BFFA5DE0':'EvolutionUnitFlow','CF57B2FBAA0A23D7D':'ExperienceControllerLead','C7EFDA1132A0C7ECC':'EvolutionQueue'}")
source=source.replace("r'[FS][0-9A-F]{16}'","r'(?:[FS][0-9A-F]{16}|new|super|__ctor__)'")
source=source.replace('reports/party-class-definitions-03.json','reports/party-context-and-flow-definitions-36.json')
runner=P/'mailbox/map_context_and_flow_super_36.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
