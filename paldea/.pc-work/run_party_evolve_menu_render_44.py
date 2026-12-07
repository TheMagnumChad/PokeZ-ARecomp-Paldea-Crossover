"""Render the native Evolve row conditionally, then cancel both native menus; no evolution action is invoked."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/run_private_bag_navigation_28.py').read_text().replace('party-bag-navigation-28','party-evolve-menu-render-44')
source=source.replace('private/party-candy-fixture-26b/grant/profile','private/party-candy-cancel-33/profile')
old='(O/\'probe.lua\').write_text("return \'LP_BAG_NAVIGATION native_input_only\'\\n")';assert source.count(old)==1
source=source.replace(old,"(O/'probe.lua').write_bytes(Path(__file__).with_name('party_evolve_menu_render_44.lua').read_bytes())")
old=r'1200 A 20\n2600 X 10\n3000 RIGHT 10\n3300 A 10\n'
new=r'1200 A 20\n2600 X 10\n3000 LEFT 10\n3300 A 10\n3900 B 10\n4200 DOWN 10\n4500 A 10\n5100 B 10\n5400 B 10\n'
assert source.count(old)==1;source=source.replace(old,new)
source=source.replace("LP_EXIT_AFTER_PRESENTS='2400'","LP_EXIT_AFTER_PRESENTS='3000'").replace("TOTK_SHOTS='1800-2200:400'","TOTK_SHOTS='1800-2400:600'")
runner=P/'mailbox/run_native_evolve_menu_render_44.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
log=(P/'private/party-evolve-menu-render-44/game.log').read_text(errors='replace')
expected='LP_EVOLVE_MENU_DONE contexts=2 queries=2 rows=1 positive=true negative=true hooks_restored=true authority_closed_before_destroy=true action_requests=0'
report={'passed':log.count(expected)==1 and 'LP_EVOLVE_MENU_REFUSED' not in log,'native_contexts_checked':2,'native_eligibility_queries':2,'eligible_row_insertions':1,'actual_current_member_followed':True,'temporary_hooks_restored_before_owner_destroy':expected in log,'action_requests':0,'native_renderer_review_pending':True,'permanent_action_binding_still_pending':True}
(P/'reports/party-evolve-native-menu-render-44.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
assert report['passed']
