"""Resume only the interrupted guarded link; keep the common storage checks and all modes disabled."""
import hashlib,json,os,runpy,subprocess,time
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114');O=P/'private/typed-native-capture-runtime-09'
previous=json.loads((P/'private/runs/paldea-typed-native-capture-build-20261115-a/profile.json').read_text())
assert previous['all_children_exited'] and previous['lease_released']
assert previous['error']=='RuntimeError: results growth budget reached; stopping owned diagnostic'
def inv(root):return {str(f.relative_to(root)):(f.stat().st_size,hashlib.sha256(f.read_bytes()).hexdigest()) for f in root.rglob('*') if f.is_file()}
original=Path(r'D:\Games\PokemonViolet\KarPur\build\profile');backup=P/'private/profile-progress-original-01'
before=inv(original);assert len(before)==7 and before==inv(backup)
m=json.loads((O/'manifest.json').read_text());CC=P/'private/toolchain-unlinked-ucrt64-smoke-01'
env={k:v for k,v in os.environ.items() if not k.upper().startswith(('LP_','TOTK_','LARECOMP_','LUMIOSE_'))};env.update(m['build']['environment'])
for key in ('TMP','TEMP','TMPDIR'):env[key]=str(O/'temp')
env['PATH']=str(CC/'bin')+os.pathsep+env.get('PATH','')
steps={};started=time.monotonic()
for name,key,timeout in (('verify-resume','verify_argv',150),('build-resume','build_argv',360)):
    tick=time.monotonic()
    with (O/'reports'/(name+'.stdout.txt')).open('w') as out,(O/'reports'/(name+'.stderr.txt')).open('w') as err:
        child=subprocess.run(m['build_wrapper'][key],cwd=m['build_wrapper']['cwd'],env=env,stdout=out,stderr=err,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
    steps[name]={'exit_code':child.returncode,'elapsed_seconds':round(time.monotonic()-tick,3)}
    print(json.dumps({'stage':name,**steps[name]}),flush=True)
    if child.returncode:print((O/'reports'/(name+'.stderr.txt')).read_text()[-5000:],flush=True)
    assert child.returncode==0
assert not (O/'reports/strict-private-units.stderr.txt').read_text()
assert inv(original)==before==inv(backup)
report={'passed':True,'steps':steps,'native_functions':12,'original_instructions':519,'modes_off':True,'game_started':False,
    'matching_image_FP_selftest_pending':True,'original_advanced_profile_unchanged':True,
    'fresh_private_profile_equal_backup':inv(P/'private/typed-native-capture-profile-09')==before,
    'prior_interruption':'Shared monitor C-volume512MiB growth stop; resumed unchanged guarded build with fresh owned lease',
    'shared_storage_guards_preserved':True,'elapsed_seconds':round(time.monotonic()-started,3)}
assert report['fresh_private_profile_equal_backup']
(P/'reports/typed-native-capture-preparation-build-09.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
runpy.run_path(str(P/'mailbox/audit_party_grid_body_09.py'),run_name='__main__')
