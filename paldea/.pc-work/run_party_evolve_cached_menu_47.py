"""Test conditional native StrBuf rows using cached eligibility; no SDK query inside context construction."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/run_native_evolve_menu_render_44.py').read_text().replace('party-evolve-menu-render-44','party-evolve-cached-menu-47')
source=source.replace("party_evolve_menu_render_44.lua","party_evolve_menu_cached_47.lua")
runner=P/'mailbox/run_native_cached_evolve_menu_47.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
log=(P/'private/party-evolve-cached-menu-47/game.log').read_text(errors='replace')
positive=log.count('LP_CACHED_EVOLVE_CONTEXT index=0 eligible=true row_added=true builder_SDK_queries=0')==1
negative=log.count('LP_CACHED_EVOLVE_CONTEXT index=1 eligible=false row_added=false builder_SDK_queries=0')==1
done='LP_CACHED_EVOLVE_DONE contexts=2 queries=2 rows=1 authority_closed_before_destroy=true hooks_restored=true action_requests=0'
report={'passed':positive and negative and log.count(done)==1 and 'LP_CACHED_EVOLVE_REFUSED' not in log,'positive_current_member':positive,'negative_current_member':negative,'native_strbuf_method_metadata_matches_stock': 'LP_CACHED_EVOLVE_LABEL native_strbuf=true stock_method_set_matches=true' in log,'builder_SDK_queries':0,'action_requests':0,'temporary_hooks_restored':done in log,'native_renderer_review_pending':True,'permanent_action_binding_still_pending':True}
(P/'reports/party-evolve-cached-native-menu-47.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True);assert report['passed']
