"""Observe the stock Bag UI on a copied candy fixture using native scripted inputs and renderer captures only."""
import hashlib,json,os,shutil,subprocess,time
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114');O=P/'private/party-bag-navigation-28';R=P/'private/vm-bridge-runtime-02'
assert json.loads((P/'reports/party-candy-private-fixture-26.json').read_text())['passed']
def inv(root):return {str(f.relative_to(root)):(f.stat().st_size,hashlib.sha256(f.read_bytes()).hexdigest()) for f in root.rglob('*') if f.is_file()}
original=Path(r'D:\Games\PokemonViolet\KarPur\build\profile');backup=P/'private/profile-progress-original-01';seed=P/'private/party-candy-fixture-26b/grant/profile'
before=inv(original);seed_before=inv(seed);assert before==inv(backup) and not O.exists()
O.mkdir();(O/'session').mkdir();(O/'shots').mkdir();shutil.copytree(seed,O/'profile')
(O/'probe.lua').write_text("return 'LP_BAG_NAVIGATION native_input_only'\n")
(O/'input.txt').write_text('1200 A 20\n2600 X 10\n3000 RIGHT 10\n3300 A 10\n')
spec=json.loads((P/'mailbox/native-field-catch-reload-game-spec-03.json').read_text());spec['command'][0]=str(R/'build/karpur.exe');spec['command'][-1]=str(O/'profile')
env={k:v for k,v in os.environ.items() if not k.upper().startswith(('LP_','TOTK_','LARECOMP_','LUMIOSE_'))};env.update(spec['env'])
env.update(TOTK_LUA_MOD_FILE=str(O/'probe.lua'),TOTK_INPUT_SCRIPT=str(O/'input.txt'),LP_EXIT_AFTER_PRESENTS='2400',TOTK_SHOTS='1800-2200:400',TOTK_SHOTS_DIR=str(O/'shots'),LP_CALCULATION_INIT='0',LP_SCALAR_PILOT='0',LP_SCALAR_ABI_OBSERVE='0',LP_VM_BRIDGE='0',LP_VM_BRIDGE_CORE='0',LP_VM_BRIDGE_HOST_SAMPLE='0',LP_FRAME_PROBE='0',LP_POSITION_PROBE='0',LP_DISPATCH_PROBE='0')
assert env['TOTK_BACKGROUND_WINDOW']=='1' and env['LP_BACKGROUND_DIAGNOSTIC']=='1' and env['TOTK_AUDIO']=='none'
started=time.monotonic()
with (O/'game.log').open('w') as log:child=subprocess.run(spec['command'],cwd=O/'session',env=env,stdout=log,stderr=subprocess.STDOUT,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW)
assert inv(original)==before==inv(backup) and inv(seed)==seed_before
shots=list((O/'shots').glob('*.png'))
report={'native_exit_code':child.returncode,'renderer_captures':len(shots),'original_save_and_candy_seed_unchanged':True,'hidden_muted_internal_script_only':True,'inventory_or_evolution_mutator_calls':0,'image_review_pending':True,'elapsed_seconds':round(time.monotonic()-started,3)}
(P/'reports/party-bag-navigation-28.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
assert child.returncode==0 and len(shots)==2
