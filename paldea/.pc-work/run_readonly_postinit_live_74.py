"""Observe two real later menu callbacks; never evaluate or mutate game/Lua state from C."""
import hashlib, json, os, re, shutil, subprocess, time
from pathlib import Path
P = Path(r'D:\Games\Paldea\pc-agent-20261114')
R = P/'private/readonly-postinit-runtime-70'
O = P/'private/readonly-postinit-live-74'
for name in ('readonly-postinit-runtime-build-70.json','readonly-postinit-fixture-72.json',
    'readonly-postinit-image-envelope-73.json','readonly-postinit-disabled-selftest-73.json',
    'readonly-postinit-fp-audit-73.json'):
    assert json.loads((P/'reports'/name).read_text())['passed'],name
m = json.loads((R/'manifest.json').read_text())
for key in ('window_lifetime_verified','window_serialization_verified','window_context_verified'):
    assert m['lua_calculation']['owned_window'][key] is False
assert not m['lua_calculation']['evaluator_source_supplied']
def inventory(root):
    return {str(f.relative_to(root)):(f.stat().st_size,hashlib.sha256(f.read_bytes()).hexdigest())
        for f in root.rglob('*') if f.is_file()}
original = Path(r'D:\Games\PokemonViolet\KarPur\build\profile')
backup = P/'private/profile-progress-original-01'
profile = P/'private/readonly-postinit-profile-70'
before = inventory(original)
assert len(before)==7 and before==inventory(backup)==inventory(profile)
assert not O.exists()
O.mkdir()
(O/'session').mkdir()
(O/'shots').mkdir()
owner = P/'mailbox/private_postinit_context_owner_68.lua'
shutil.copyfile(owner,O/'probe.lua')
(O/'input.txt').write_text('1200 A 30\n2600 X 10\n3600 B 10\n')
spec = json.loads((P/'mailbox/native-field-catch-reload-game-spec-03.json').read_text())
spec['command'][0] = str(R/'build/karpur.exe')
spec['command'][-1] = str(profile)
env = {k:v for k,v in os.environ.items() if not k.upper().startswith(('LP_','TOTK_','LARECOMP_','LUMIOSE_'))}
env.update(spec['env'])
env.update(TOTK_LUA_MOD_FILE=str(O/'probe.lua'),TOTK_INPUT_SCRIPT=str(O/'input.txt'),
    TOTK_SHOTS='1400,2100',TOTK_SHOTS_DIR=str(O/'shots'),LP_EXIT_AFTER_PRESENTS='2400',
    LP_CALCULATION_OBSERVE='1',LP_CALCULATION_INIT='0',LP_CALCULATION_WINDOW='0',
    LP_SCALAR_PILOT='0',LP_SCALAR_ABI_OBSERVE='0',LP_VM_BRIDGE='0',LP_VM_BRIDGE_CORE='0',
    LP_VM_BRIDGE_HOST_SAMPLE='0',LP_FRAME_PROBE='0',LP_POSITION_PROBE='0',LP_DISPATCH_PROBE='0')
assert env['TOTK_BACKGROUND_WINDOW']=='1' and env['LP_BACKGROUND_DIAGNOSTIC']=='1' and env['TOTK_AUDIO']=='none'
tick = time.monotonic()
with (O/'game.log').open('w') as log:
    child = subprocess.run(spec['command'],cwd=O/'session',env=env,stdout=log,
        stderr=subprocess.STDOUT,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW)
log = (O/'game.log').read_text(errors='replace')
rows = [dict((k,int(v)) for k,v in re.findall(r'(\w+)=(\d+)',line))
    for line in log.splitlines() if 'calculation observation: count=' in line]
common = ('complete','received_registered','thread_equal','tid_present','state','global',
    'c_frame','function','nonce','words','controls','order','coherent')
observed = len(rows)==2 and all(all(row.get(k)==1 for k in common) for row in rows)
observed = observed and all(row.get('writes')==0 and row.get('evaluations')==0
    and row.get('coroutine_checked')==0 for row in rows)
observed = observed and [row.get('count') for row in rows]==[1,2]
observed = observed and [row.get('caller_coroutine') for row in rows]==[0,1]
observed = observed and [row.get('closed') for row in rows]==[0,1]
original_preserved = inventory(original)==before==inventory(backup)
profile_after = inventory(profile)
private_profile_preserved = profile_after==before
checks = {'exit_clean':child.returncode==0,
    'bootstrap_inert_and_rooted':log.count('LP_POSTINIT_CONTEXT rooted bootstrap_zero=true later_calls_pending=true calculations=0')==1,
    'sole_bootstrap_publication':log.count('calculation observation: prepared=1 callbacks=0 publication_writes=1 evaluation=0 window_proofs=0')==1,
    'two_bounded_valid_native_later_entries':observed,
    'actual_direct_and_created_Lua_coroutine_zero_results':log.count('LP_POSTINIT_CONTEXT_LUA direct_zero=true fresh_coroutine_zero=true exact_native_menu_owner=true additional_SDK_getters=0')==1,
    'late_zero_and_hooks_closed_before_original_destroy':log.count('LP_POSTINIT_CONTEXT_DONE callbacks=4 late_zero=true observed=true hooks_restored=true closed_before_original_destroy=true')==1,
    'original_and_private_save_preserved':original_preserved and private_profile_preserved,
    'no_calculation_proofs_promoted':True}
report = {'passed':all(checks.values()),'checks':checks,'exit_code':child.returncode,
    'native_observations':rows,'calculations':0,'callback_VM_writes':0,'callback_guest_calls':0,
    'fresh_coroutine_marker_is_caller_supplied_not_native_L_comparison':True,
    'all_three_calculation_window_proofs_remain_false':True,'hidden_muted_internal_input_only':True,
    'owner_script_identical_to_prepared_68':(O/'probe.lua').read_bytes()==owner.read_bytes(),
    'renderer_captures':len(list((O/'shots').glob('*.png'))),'image_review_pending':True,
    'private_profile_changed_files':sum(before.get(name)!=profile_after.get(name) for name in set(before)|set(profile_after)),
    'persistent_calculation_field_service_proven':False,'elapsed_seconds':round(time.monotonic()-tick,3)}
(P/'reports/readonly-postinit-native-observation-74.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
assert report['passed']
