"""Run matched cloud native observer fixtures on Windows without loading game data."""
import argparse, hashlib, json, os, subprocess, sys, types, unittest
from pathlib import Path
sys.dont_write_bytecode = True
P = Path(r'D:\Games\Paldea\pc-agent-20261114')
parser = argparse.ArgumentParser()
parser.add_argument('--commit',required=True)
args = parser.parse_args()
assert len(args.commit)==7 and all(c in '0123456789abcdef' for c in args.commit)
S = P/'private'/('readonly-source-'+args.commit)
R = P/'private/vm-bridge-runtime-02/runtime'
O = P/'private/readonly-postinit-fixture-72'
assert not O.exists()
O.mkdir()
temp = O/'temp'
temp.mkdir()
for name in ('TEMP','TMP','TMPDIR'):
    os.environ[name] = str(temp)
compiler = P/'private/toolchain-unlinked-ucrt64-smoke-01/bin/clang.exe'
os.environ['LP_LEAF_TEST_CLANG'] = str(compiler)
os.environ['PATH'] = str(compiler.parent)+os.pathsep+os.environ.get('PATH','')
sys.path.insert(0,str(S))
run = subprocess.run
records = []
def hidden_run(*a,**kw):
    kw['creationflags'] = kw.get('creationflags',0)|subprocess.CREATE_NO_WINDOW
    result = run(*a,**kw)
    if isinstance(result.stdout,str) and result.stdout.startswith('{'):
        value = json.loads(result.stdout)
        if 'checks' in value:
            records.append(value)
    return result
subprocess.run = hidden_run
native_path = S/'tests/test_lua_calculation_modes.py'
source = native_path.read_text()
for old,new in {
    '(ROOT / "KarPur/runtime/cpu.h")':'(Path('+repr(str(R))+') / "cpu.h")',
    'str(ROOT / "KarPur/runtime")':'str(Path('+repr(str(R))+'))',
}.items():
    assert source.count(old)==1,(old,source.count(old))
    source = source.replace(old,new)
module = types.ModuleType('private_readonly_postinit_modes')
module.__file__ = str(native_path)
exec(compile(source,str(native_path),'exec'),module.__dict__)
suite = unittest.defaultTestLoader.loadTestsFromModule(module)
native_count = suite.countTestCases()
assert native_count >= 14
prep_path = S/'tests/test_prepare_lua_calculation.py'
source = prep_path.read_text()
for old,new in {
    '(ROOT / "KarPur/runtime/lua_mod.c")':'(Path('+repr(str(P/'private/frame-probe-01/runtime/lua_mod.c'))+'))',
    '(ROOT / "KarPur/LICENSE")':'(Path('+repr(str(P/'private/frame-probe-01/licenses/KarPur-LICENSE'))+'))',
}.items():
    assert source.count(old)==1,(old,source.count(old))
    source = source.replace(old,new)
prep = types.ModuleType('private_readonly_postinit_preparer')
prep.__file__ = str(prep_path)
exec(compile(source,str(prep_path),'exec'),prep.__dict__)
selected = [name for name in unittest.defaultTestLoader.getTestCaseNames(prep.PrepareLuaCalculationTests)
    if 'observation' in name]
assert len(selected)>=2
suite.addTests(prep.PrepareLuaCalculationTests(name) for name in selected)
expected = suite.countTestCases()
with (O/'unittest.log').open('w') as log:
    result = unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
report = {'passed':result.wasSuccessful() and result.testsRun==expected and not result.skipped,
    'source_commit':args.commit,'tests_run':result.testsRun,'native_test_groups':native_count,
    'observation_preparer_tests':selected,'skips':len(result.skipped),'native_case_reports':len(records),
    'actual_public_Cpu_and_FP_headers':True,'header_and_public_code_read_paths_only_adapted':True,
    'all_children_hidden':True,'game_or_installed_archive_access':False,'runtime_modes_enabled':False,
    'fixture_source_sha256':hashlib.sha256(native_path.read_bytes()).hexdigest(),'case_reports':records}
(P/'reports/readonly-postinit-fixture-72.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('fixture_source_sha256','case_reports')}),flush=True)
if not report['passed']:
    print((O/'unittest.log').read_text(),flush=True)
assert report['passed']
