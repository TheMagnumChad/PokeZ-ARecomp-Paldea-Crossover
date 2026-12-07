"""Build one private read-only post-init observer; no calculation window or evaluator is enabled."""
import argparse, hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
P = Path(r'D:\Games\Paldea\pc-agent-20261114')
parser = argparse.ArgumentParser()
parser.add_argument('--commit', required=True)
args = parser.parse_args()
assert len(args.commit) == 7 and all(c in '0123456789abcdef' for c in args.commit)
S = P/'private'/('readonly-source-'+args.commit)
O = P/'private/readonly-postinit-runtime-70'
profile = P/'private/readonly-postinit-profile-70'
assert not O.exists() and not profile.exists()
proof = json.loads((P/'reports/readonly-postinit-fixture-72.json').read_text())
assert proof['passed'] and proof['source_commit'] == args.commit
sys.path.insert(0, str(S))
from tools.prepare_lua_calculation import prepare, MODES, WINDOW_PROOFS
assert 'LP_CALCULATION_OBSERVE' in MODES
contract = P/'mailbox/readonly-postinit-bootstrap-contract-70.json'
assert not contract.exists()
# This is the already validated short loader bootstrap, not a claim about any later callback.
contract.write_text(json.dumps({'schema_version':1, 'owned_bootstrap_verified':True},indent=2)+'\n')
def inventory(root):
    result = {}
    for f in root.rglob('*'):
        st = f.lstat()
        assert not f.is_symlink() and not (getattr(st,'st_file_attributes',0)&0x400)
        if f.is_file():
            result[str(f.relative_to(root))] = (st.st_size, hashlib.sha256(f.read_bytes()).hexdigest())
    return result
original = Path(r'D:\Games\PokemonViolet\KarPur\build\profile')
backup = P/'private/profile-progress-original-01'
before = inventory(original)
assert len(before) == 7 and before == inventory(backup)
tick = time.monotonic()
m = prepare(P/'private/frame-probe-01/manifest.json', S, O,
    abi=P/'private/scalar-abi-verified-03.json', observation_contract=contract)
assert not m['lua_calculation']['evaluator_verified']
assert not m['lua_calculation']['evaluator_source_supplied']
assert not any(m['lua_calculation']['owned_window'][name] for name in WINDOW_PROOFS)
assert all(m['run']['environment'][name] == '0' for name in MODES)
shutil.copytree(backup, profile)
for name in ('build','run'):
    argv = m[name]['argv']
    argv[argv.index('--profile')+1] = str(profile)
CC = P/'private/toolchain-unlinked-ucrt64-smoke-01'
m['build']['environment']['KARPUR_UCRT'] = str(CC)
(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
env = {k:v for k,v in os.environ.items() if not k.upper().startswith(('LP_','TOTK_','LARECOMP_','LUMIOSE_'))}
env.update(m['build']['environment'])
temp = O/'temp'
temp.mkdir()
for name in ('TEMP','TMP','TMPDIR'):
    env[name] = str(temp)
env['PATH'] = str(CC/'bin')+os.pathsep+env.get('PATH','')
steps = {}
def step(name, argv, cwd, timeout):
    start = time.monotonic()
    with (O/'reports'/(name+'.stdout.txt')).open('w') as out, (O/'reports'/(name+'.stderr.txt')).open('w') as err:
        child = subprocess.run(argv,cwd=cwd,env=env,stdout=out,stderr=err,timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW)
    steps[name] = {'exit_code':child.returncode,'elapsed_seconds':round(time.monotonic()-start,3)}
    print(json.dumps({'stage':name,**steps[name]}),flush=True)
    if child.returncode:
        print((O/'reports'/(name+'.stderr.txt')).read_text()[-6000:],flush=True)
    assert child.returncode == 0, name
runtime = O/'runtime'
strict = [str(CC/'bin/clang.exe'),'-std=gnu17','-fsyntax-only','-Wall','-Wextra','-Werror',
    '-Wno-unused-label','-mavx2','-mfma','-mbmi2','-isystem',str(runtime)]
units = ('lp_calculation_backend.c','lp_lua_calculation_native.c','lp_lua_calculation.c',
    'lp_calculation.c','lp_lua_scalar_pilot.c')
step('strict-private-units',strict+[str(runtime/name) for name in units],O,60)
assert not (O/'reports/strict-private-units.stderr.txt').read_text().strip()
step('verify',m['build_wrapper']['verify_argv'],m['build_wrapper']['cwd'],150)
step('build',m['build_wrapper']['build_argv'],m['build_wrapper']['cwd'],360)
assert inventory(original) == before == inventory(backup) == inventory(profile)
report = {'passed':True,'source_commit':args.commit,'steps':steps,'modes_off':True,
    'game_started':False,'backend_or_calculation_window_enabled':False,
    'all_three_window_proofs_false':True,'matching_image_FP_selftest_pending':True,
    'original_and_fresh_private_profiles_preserved':True,
    'elapsed_seconds':round(time.monotonic()-tick,3)}
(P/'reports/readonly-postinit-runtime-build-70.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
