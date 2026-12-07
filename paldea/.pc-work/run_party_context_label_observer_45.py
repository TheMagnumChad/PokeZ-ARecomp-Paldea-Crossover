"""Observe stock native label types with exact original varargs and no added SDK call or row."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/run_private_bag_navigation_28.py').read_text().replace('party-bag-navigation-28','party-context-label-observation-45')
source=source.replace('private/party-candy-fixture-26b/grant/profile','private/party-candy-cancel-33/profile')
old='(O/\'probe.lua\').write_text("return \'LP_BAG_NAVIGATION native_input_only\'\\n")';assert source.count(old)==1
source=source.replace(old,"(O/'probe.lua').write_bytes(Path(__file__).with_name('party_context_label_observer_45.lua').read_bytes())")
old=r'1200 A 20\n2600 X 10\n3000 RIGHT 10\n3300 A 10\n'
new=r'1200 A 20\n2600 X 10\n3000 LEFT 10\n3300 A 10\n3900 B 10\n'
assert source.count(old)==1;source=source.replace(old,new)
runner=P/'mailbox/run_context_label_observation_45.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
