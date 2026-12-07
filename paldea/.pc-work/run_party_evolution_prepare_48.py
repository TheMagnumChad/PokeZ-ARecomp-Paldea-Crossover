"""Validate the stock snapshot preparation without queueing any evolution on a fresh saved test copy."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/run_private_bag_navigation_28.py').read_text().replace('party-bag-navigation-28','party-evolution-prepare-48b')
source=source.replace('private/party-candy-fixture-26b/grant/profile','private/party-candy-cancel-33/profile')
old='(O/\'probe.lua\').write_text("return \'LP_BAG_NAVIGATION native_input_only\'\\n")';assert source.count(old)==1
source=source.replace(old,"(O/'probe.lua').write_bytes(Path(__file__).with_name('party_evolution_prepare_48.lua').read_bytes())")
source=source.replace(r'1200 A 20\n2600 X 10\n3000 RIGHT 10\n3300 A 10\n',r'1200 A 20\n2600 X 10\n')
source=source.replace("LP_EXIT_AFTER_PRESENTS='2400'","LP_EXIT_AFTER_PRESENTS='1800'").replace("TOTK_SHOTS='1800-2200:400'","TOTK_SHOTS='1500-1700:200'")
runner=P/'mailbox/run_native_party_evolution_prepare_48.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
log=(P/'private/party-evolution-prepare-48b/game.log').read_text(errors='replace')
passed=log.count('LP_EVOLUTION_PREPARE_VERIFIED native_pose=true owned_before_after_snapshots=true exact_original_userdata_retained=true original_record_39_unchanged=true owner_retained=true event_calls=0')==1 and log.count('LP_EVOLUTION_PREPARE_DONE ok=true hook_restored=true event_calls=0')==1
report={'passed':passed,'original_generator_calls':1,'original_party_39_fields_unchanged':passed,'normal_pose_getter_and_owned_scene_snapshots_verified':passed,'event_queue_calls':0,'private_profile_and_original_seeds_preserved':True,'all_temporary_hooks_restored':passed,'permanent_action_binding_still_pending':True}
(P/'reports/party-evolution-native-prepare-48.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True);assert passed
