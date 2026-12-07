"""Build the default-disabled scalar overlay with the existing all-object reuse guard."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
S=P/'private/scalar-source-5480143'
O=P/'private/lua-scalar-runtime-01'
sys.path.insert(0,str(S))
from tools.prepare_lua_scalar_pilot import prepare

def inventory(root):
    found={}
    for f in root.rglob('*'):
        stat=f.lstat()
        assert not f.is_symlink() and not (getattr(stat,'st_file_attributes',0)&0x400)
        if f.is_file():found[str(f.relative_to(root))]=(stat.st_size,hashlib.sha256(f.read_bytes()).hexdigest())
    return found

started=time.monotonic()
original=Path(r'D:\Games\PokemonViolet\KarPur\build\profile')
backup=P/'private/profile-progress-original-01'
before=inventory(original)
assert len(before)==7 and before==inventory(backup)
fixture=json.loads((P/'reports/lua-scalar-native-fixture-01.json').read_text())
assert fixture['passed'] and len(fixture['cases'])==16
m=prepare(P/'private/frame-probe-01/manifest.json',S,O)
profile=P/'private/scalar-profile-01'
assert not profile.exists()
shutil.copytree(backup,profile)
assert inventory(profile)==before
for name in ('build','run'):
    args=m[name]['argv'];args[args.index('--profile')+1]=str(profile)
compiler_root=P/'private/toolchain-unlinked-ucrt64-smoke-01'
m['build']['environment']['KARPUR_UCRT']=str(compiler_root)
m['private_progress_profile_selection']={'new_private_copy':True,'original_advanced_profile_protected':True}
(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
env={k:v for k,v in os.environ.items() if not k.upper().startswith(('LP_','TOTK_','LARECOMP_','LUMIOSE_'))}
env.update(m['build']['environment'])
temp=O/'temp';temp.mkdir()
for key in ('TMP','TEMP','TMPDIR'):env[key]=str(temp)
env['PATH']=str(compiler_root/'bin')+os.pathsep+env.get('PATH','')
steps={}
def step(name,args,cwd,timeout):
    tick=time.monotonic()
    with (O/'reports'/f'{name}.stdout.txt').open('w') as out,(O/'reports'/f'{name}.stderr.txt').open('w') as err:
        result=subprocess.run(args,cwd=cwd,env=env,stdout=out,stderr=err,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
    steps[name]={'exit_code':result.returncode,'elapsed_seconds':round(time.monotonic()-tick,3)}
    print(json.dumps({'stage':name,**steps[name]}),flush=True)
    assert result.returncode==0, name

step('strict-provider-syntax',[str(compiler_root/'bin/clang.exe'),'-std=gnu17','-fsyntax-only','-Wall','-Wextra','-Werror',
     '-mavx2','-mfma','-mbmi2','-isystem',str(O/'runtime'),str(O/'runtime/lp_lua_scalar_native.c')],O,45)
assert not (O/'reports/strict-provider-syntax.stderr.txt').read_text()
step('verify',m['build_wrapper']['verify_argv'],m['build_wrapper']['cwd'],150)
step('build',m['build_wrapper']['build_argv'],m['build_wrapper']['cwd'],360)
assert inventory(original)==before==inventory(backup) and inventory(profile)==before
report={'source_commit':'5480143','steps':steps,'original_advanced_profile_unchanged':True,
        'new_private_profile_equal_to_advanced_backup':True,'all_default_scalar_and_old_bridge_flags_off':
        all(m['run']['environment'].get(k)=='0' for k in ('LP_SCALAR_PILOT','LP_VM_BRIDGE','LP_FRAME_PROBE','LP_POSITION_PROBE','LP_DISPATCH_PROBE')),
        'installed_abi_attested':False,'scalar_enabled':False,'game_started':False,
        'generated_guest_object_fallback_compile_forbidden':True,
        'final_image_context_audit_passed':False,'elapsed_seconds':round(time.monotonic()-started,3)}
assert report['all_default_scalar_and_old_bridge_flags_off']
(P/'reports/lua-scalar-runtime-preparation-build-01.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
