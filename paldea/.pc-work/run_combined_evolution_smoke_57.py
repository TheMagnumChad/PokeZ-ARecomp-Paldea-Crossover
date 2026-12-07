"""Cancel, reopen and successfully retry evolution through the combined playable launcher."""
import hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
PACKAGE=P/'playable/native-prototype-02'
sys.path.insert(0,str(PACKAGE))
import play
O=P/'private/combined-evolution-launch-smoke-57'
seed=P/'private/party-candy-cancel-33/profile'
assert not O.exists()
O.mkdir();profile=O/'profile'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
def inv(root):
    return {str(f.relative_to(root)):(f.stat().st_size,sha(f)) for f in root.rglob('*') if f.is_file()}
before=inv(PACKAGE/'profile');seed_before=inv(seed)
original=Path(r'D:\Games\PokemonViolet\KarPur\build\profile');original_before=inv(original)
assert original_before==inv(P/'private/profile-progress-original-01')
shutil.copytree(seed,profile)
_,config_path=play.prepare_spec(profile,hidden=True)
config=json.loads(config_path.read_text());session=config_path.parent
shots=session/'shots';shots.mkdir()
inputs=[(1200,'A',20),(2600,'X',10),(3000,'LEFT',10),(3300,'A',10),
        (4000,'UP',10),(4500,'UP',10),(5000,'A',10)]
inputs.extend((tick,'B',10) for tick in range(6500,10900,400))
inputs.extend([(11800,'X',10),(12200,'LEFT',10),(12600,'A',10),
               (13300,'UP',10),(13800,'UP',10),(14300,'A',10)])
inputs.extend((tick,'A',10) for tick in range(17000,20200,400))
inputs.extend([(21400,'X',10),(21800,'LEFT',10),(22200,'A',10),
               (22800,'B',10),(23200,'R',10),(23600,'A',10)])
input_path=session/'input.txt'
input_path.write_text(''.join(f'{tick} {key} {duration}\n' for tick,key,duration in inputs))
config['extra_env']={'LP_EXIT_AFTER_PRESENTS':'12600','TOTK_INPUT_SCRIPT':str(input_path),
                     'TOTK_SHOTS':'6000-12400:400','TOTK_SHOTS_DIR':str(shots)}
config_path.write_text(json.dumps(config,indent=2)+'\n')
with (O/'launcher.log').open('w') as out:
    child=subprocess.run([sys.executable,str(PACKAGE/'run_session.py'),str(config_path)],
                         stdout=out,stderr=subprocess.STDOUT,timeout=330,
                         creationflags=subprocess.CREATE_NO_WINDOW)
log=(session/'game.log').read_text(errors='replace')
checks={
    'native_exit_clean':child.returncode==0,
    'both_features_installed':'LP_PARTY_EVOLVE installed' in log and 'LP_FIELD_CATCH installed' in log,
    'one_native_cancel_result':log.count('LP_PARTY_EVOLVE_RESULT operation=1 outcome=cancelled original_39_unchanged=true native_eligible=true')==1,
    'retry_completes_native_evolution':log.count('LP_PARTY_EVOLVE_RESULT operation=2 outcome=committed expected_native_species_form=true')==1,
    'two_original_events_and_owned_units':log.count('LP_PARTY_EVOLVE_QUEUED ')==2 and log.count('LP_PARTY_EVOLVE_UNIT operation=')==2,
    'both_events_wait_for_native_menu_destruction':all(
        log.find('LP_PARTY_EVOLVE_QUEUED operation='+str(i)+' ')>log.find('LP_PARTY_EVOLVE_MENU_DESTROYED operation='+str(i)+' original_destroy_returned=true event_calls=0')>=0
        for i in (1,2)),
    'opportunity_reoffered':log.count('LP_PARTY_EVOLVE_OFFER ')==2,
    'highlight_requires_confirmation':log.find('LP_PARTY_EVOLVE_SELECTED index=0 ')>log.find('input: script frame 2501 tick 5001: A')>=0 and log.rfind('LP_PARTY_EVOLVE_SELECTED index=0 ')>log.find('input: script frame 7151 tick 14301: A')>=0,
    'fresh_native_owners_for_cancel_and_success':'LP_PARTY_EVOLVE_OWNER generation=3' in log,
    'no_capture_triggered_by_party_or_evolution_input':'status=awaiting_retirement' not in log and 'status=committed native_field_gesture_triggered' not in log,
    'no_feature_refusal':'LP_PARTY_EVOLVE_REFUSED' not in log and 'status=stopped' not in log,
    'all_original_seed_and_playable_profiles_preserved':inv(PACKAGE/'profile')==before and inv(seed)==seed_before and inv(original)==original_before,
}
report={'passed':all(checks.values()),'checks':checks,'packaged_launcher_path_used':True,
        'session':str(session),'normal_save_renderer_review_pending':True,
        'hidden_muted_internal_input_only':True}
(P/'reports/combined-evolution-launch-smoke-57.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True);assert report['passed']
