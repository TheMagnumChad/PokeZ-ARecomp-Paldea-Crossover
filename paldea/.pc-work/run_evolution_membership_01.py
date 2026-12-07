"""Inspect exactly 56 party/evolution member slots in hidden Violet; do not call any candidate."""
import hashlib,json,os,re,shutil,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114');O=P/'private/evolution-membership-01'
def inv(root):
    return {str(f.relative_to(root)):(f.stat().st_size,hashlib.sha256(f.read_bytes()).hexdigest()) for f in root.rglob('*') if f.is_file()}
original=Path(r'D:\Games\PokemonViolet\KarPur\build\profile');backup=P/'private/profile-progress-original-01'
before=inv(original);assert len(before)==7 and before==inv(backup) and not O.exists()
O.mkdir();(O/'session').mkdir();shutil.copytree(backup,O/'profile')
source=Path(r'C:\Users\sjbel\OneDrive\Documents\ChatGPT\Pokemon Legends Paldea\.pc-work\evolution_membership_01.lua')
shutil.copyfile(source,O/'probe.lua');(O/'input.txt').write_text('1200 A 30\n')
spec=json.loads((P/'mailbox/native-field-catch-reload-game-spec-03.json').read_text())
spec['command'][0]=str(P/'private/vm-bridge-runtime-02/build/karpur.exe');spec['command'][-1]=str(O/'profile')
env={k:v for k,v in os.environ.items() if not k.upper().startswith(('LP_','TOTK_','LARECOMP_','LUMIOSE_'))}
env.update(spec['env'])
for key in ('TOTK_SHOTS','TOTK_SHOTS_DIR'):env.pop(key,None)
env.update(TOTK_LUA_MOD_FILE=str(O/'probe.lua'),TOTK_INPUT_SCRIPT=str(O/'input.txt'),LP_EXIT_AFTER_PRESENTS='2400',
    LP_SCALAR_PILOT='0',LP_SCALAR_ABI_OBSERVE='0',LP_VM_BRIDGE='0',LP_VM_BRIDGE_CORE='0',LP_FRAME_PROBE='0',LP_POSITION_PROBE='0',LP_DISPATCH_PROBE='0')
assert env['TOTK_BACKGROUND_WINDOW']=='1' and env['LP_BACKGROUND_DIAGNOSTIC']=='1' and env['TOTK_AUDIO']=='none'
tick=time.monotonic()
with (O/'game.log').open('w') as log:
    child=subprocess.run(spec['command'],cwd=O/'session',env=env,stdout=log,stderr=subprocess.STDOUT,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW)
text=(O/'game.log').read_text(errors='replace')
rows=[]
for line in text.splitlines():
    if 'LP_EVOLVE_MEMBER class=' in line:rows.append(dict(re.findall(r'(\w+)=(\w+)',line)))
summary='LP_EVOLVE_MEMBERSHIP complete checks=56' in text
assert inv(original)==before==inv(backup)
report={'passed':child.returncode==0 and summary and len(rows)==56,'exit_code':child.returncode,
    'bounded_membership_checks':len(rows),'candidate_calls':0,'gameplay_mutations':0,
    'hidden_muted_internal_script_only':True,'original_advanced_profile_unchanged':True,
    'function_members_found':sum(row['value_type']=='function' for row in rows),'members':rows,
    'normal_evolution_or_menu_binding_proven':False,'elapsed_seconds':round(time.monotonic()-tick,3)}
(P/'reports/party-evolution-membership-live-01.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='members'}),flush=True)
assert report['passed']
