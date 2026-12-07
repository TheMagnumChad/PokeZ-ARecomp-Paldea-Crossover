"""Focused Windows checks of the new authored calculation core/current-stack adapter against the actual public Cpu."""
import hashlib,importlib.util,json,os,shutil,subprocess,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114');S=P/'private/scalar-source-2719113'
R=P/'private/vm-bridge-runtime-02/runtime';O=P/'private/typed-calculation-fixture-08b'
assert not O.exists();O.mkdir();temp=O/'temp';temp.mkdir()
for key in ('TMP','TEMP','TMPDIR'):os.environ[key]=str(temp)
compiler=P/'private/toolchain-unlinked-ucrt64-smoke-01/bin/clang.exe'
os.environ['LP_LEAF_TEST_CLANG']=str(compiler);os.environ['PATH']=str(compiler.parent)+os.pathsep+os.environ.get('PATH','')
# This private unlinked toolchain has working Clang headers; its incidental GCC executable has no C sysroot.
# Select the actual supported compiler explicitly. No Cpu/header/test source is substituted.
which=shutil.which
shutil.which=lambda name,*args,**kwargs:None if name=='gcc' else which(name,*args,**kwargs)
run=subprocess.run;records=[]
def hidden_run(*args,**kwargs):
    kwargs['creationflags']=kwargs.get('creationflags',0)|subprocess.CREATE_NO_WINDOW
    result=run(*args,**kwargs)
    if isinstance(result.stdout,str) and result.stdout.startswith('{'):
        report=json.loads(result.stdout)
        if 'checks' in report:records.append(report)
    return result
subprocess.run=hidden_run
suite=unittest.TestSuite()
for name in ('test_calculation','test_lua_calculation'):
    spec=importlib.util.spec_from_file_location('private_'+name,S/'tests'/(name+'.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    if name=='test_lua_calculation':module.RUNTIME=R
    suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
with (O/'unittest.log').open('w') as log:
    result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
report={'passed':result.wasSuccessful() and result.testsRun==13 and not result.skipped,
    'windows_native':True,'tests_run':result.testsRun,'skips':len(result.skipped),'authored_native_cases':len(records),
    'case_reports':records,'actual_Cpu_header_used':True,'all_child_processes_hidden':True,'game_started':False,
    'compiler_selection':'working native Clang; incidental GCC with missing C sysroot omitted',
    'source_sha256':{name:hashlib.sha256((S/'integration/karpur'/name).read_bytes()).hexdigest()
                     for name in ('lp_calculation.c','lp_calculation.h','lp_lua_calculation.c','lp_lua_calculation.h')}}
(P/'reports/typed-calculation-native-fixture-08.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('case_reports','source_sha256')}),flush=True)
if not report['passed']:print((O/'unittest.log').read_text(),flush=True)
assert report['passed']
