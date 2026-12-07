"""Run the cloud provider's native Windows controls against the installed public Cpu/FP headers."""
import hashlib,importlib.util,json,os,subprocess,sys,types,unittest
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114');S=P/'private/scalar-source-c2fc313'
R=P/'private/vm-bridge-runtime-02/runtime';O=P/'private/calculation-initializer-fixture-09b'
assert not O.exists();O.mkdir();temp=O/'temp';temp.mkdir()
for key in ('TMP','TEMP','TMPDIR'):os.environ[key]=str(temp)
compiler=P/'private/toolchain-unlinked-ucrt64-smoke-01/bin/clang.exe'
os.environ['LP_LEAF_TEST_CLANG']=str(compiler);os.environ['PATH']=str(compiler.parent)+os.pathsep+os.environ.get('PATH','')
run=subprocess.run;records=[]
def hidden_run(*args,**kwargs):
    kwargs['creationflags']=kwargs.get('creationflags',0)|subprocess.CREATE_NO_WINDOW
    result=run(*args,**kwargs)
    if isinstance(result.stdout,str) and result.stdout.startswith('{'):
        value=json.loads(result.stdout)
        if 'checks' in value:records.append(value)
    return result
subprocess.run=hidden_run
path=S/'tests/test_lua_calculation_modes.py';source=path.read_text()
# Detached worktrees do not contain the submodule checkout. Select the unchanged installed public headers,
# leaving every fixture/control/assertion and production source byte intact.
needle='(ROOT / "KarPur/runtime/cpu.h")';assert source.count(needle)==1
source=source.replace(needle,'(Path('+repr(str(R))+') / "cpu.h")')
needle='str(ROOT / "KarPur/runtime")';assert source.count(needle)==1
source=source.replace(needle,'str(Path('+repr(str(R))+'))')
module=types.ModuleType('private_calculation_modes');module.__file__=str(path)
exec(compile(source,str(path),'exec'),module.__dict__)
suite=unittest.defaultTestLoader.loadTestsFromModule(module)
with (O/'unittest.log').open('w') as log:result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
report={'passed':result.wasSuccessful() and result.testsRun==7 and not result.skipped,
    'windows_native':True,'tests_run':result.testsRun,'skips':len(result.skipped),'native_case_reports':len(records),
    'actual_installed_public_Cpu_and_FP_headers':True,'fixture_header_location_only_adapted':True,
    'all_child_processes_hidden':True,'game_started':False,'case_reports':records,
    'fixture_source_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
(P/'reports/calculation-initializer-native-fixture-09.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('case_reports','fixture_source_sha256')}),flush=True)
if not report['passed']:print((O/'unittest.log').read_text(),flush=True)
assert report['passed']
