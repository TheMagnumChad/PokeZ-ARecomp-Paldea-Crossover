"""Read native UI method identifiers from the actual menu owner, hidden/script-only on a disposable save copy."""
import hashlib,json,os,re,shutil,subprocess,time
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114');R=P/'private/vm-bridge-runtime-02';O=P/'private/party-grid-metadata-11'
assert not O.exists()
assert json.loads((P/'reports/party-native-eligibility-live-08.json').read_text())['passed']
assert json.loads((P/'reports/grid-controller-definitions-10.json').read_text())['assignments']==1
def inv(root):return {str(f.relative_to(root)):(f.stat().st_size,hashlib.sha256(f.read_bytes()).hexdigest()) for f in root.rglob('*') if f.is_file()}
original=Path(r'D:\Games\PokemonViolet\KarPur\build\profile');backup=P/'private/profile-progress-original-01'
before=inv(original);assert len(before)==7 and before==inv(backup)
O.mkdir();(O/'session').mkdir();shutil.copytree(backup,O/'profile')
(O/'probe.lua').write_bytes(Path(__file__).with_name('party_grid_metadata_11.lua').read_bytes())
(O/'input.txt').write_text('1200 A 30\n2600 X 10\n3500 B 10\n')
spec=json.loads((P/'mailbox/native-field-catch-reload-game-spec-03.json').read_text())
spec['command'][0]=str(R/'build/karpur.exe');spec['command'][-1]=str(O/'profile')
env={k:v for k,v in os.environ.items() if not k.upper().startswith(('LP_','TOTK_','LARECOMP_','LUMIOSE_'))};env.update(spec['env'])
for key in ('TOTK_SHOTS','TOTK_SHOTS_DIR'):env.pop(key,None)
env.update(TOTK_LUA_MOD_FILE=str(O/'probe.lua'),TOTK_INPUT_SCRIPT=str(O/'input.txt'),LP_EXIT_AFTER_PRESENTS='2000',
    LP_CALCULATION_INIT='0',LP_SCALAR_PILOT='0',LP_SCALAR_ABI_OBSERVE='0',LP_VM_BRIDGE='0',LP_VM_BRIDGE_CORE='0',
    LP_VM_BRIDGE_HOST_SAMPLE='0',LP_FRAME_PROBE='0',LP_POSITION_PROBE='0',LP_DISPATCH_PROBE='0')
assert env['TOTK_BACKGROUND_WINDOW']=='1' and env['LP_BACKGROUND_DIAGNOSTIC']=='1' and env['TOTK_AUDIO']=='none'
tick=time.monotonic()
with (O/'game.log').open('w') as log:
    child=subprocess.run(spec['command'],cwd=O/'session',env=env,stdout=log,stderr=subprocess.STDOUT,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW)
log=(O/'game.log').read_text(errors='replace');metadata=[]
for line in log.splitlines():
    if line.startswith('LP_GRID_META'):
        prefix=line.split(' ',1)[0];fields=dict(re.findall(r'(\w+)=([A-Za-z0-9_]+)',line))
        metadata.append({'event':prefix,**fields})
done=[r for r in metadata if r['event']=='LP_GRID_META_DONE']
targets=[r for r in metadata if r['event']=='LP_GRID_META']
assert inv(original)==before==inv(backup)
report={'passed':child.returncode==0 and len(done)==1 and done[0].get('lua_ok')=='true' and len(targets)==2
        and all(r.get('object_type')=='userdata' and r.get('index_type')=='table' and r.get('enumeration_complete')=='true' for r in targets),
    'exit_code':child.returncode,'actual_menu_owner':True,'candidate_SDK_calls':0,'metadata':metadata,
    'original_advanced_profile_unchanged':True,'hidden_muted_internal_script_only':True,'elapsed_seconds':round(time.monotonic()-tick,3)}
(P/'reports/party-grid-native-metadata-11.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='metadata'}),flush=True)
assert report['passed']
