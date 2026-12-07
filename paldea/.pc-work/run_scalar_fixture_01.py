"""Windows check of cloud-authored scalar core through the actual local dispatch/hostfn sources."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
S=P/'private/scalar-source-5480143'
R=P/'private/vm-bridge-runtime-02/runtime'
O=P/'private/lua-scalar-fixture-01'
O.mkdir()
temp=O/'temp';temp.mkdir()
for key in ('TMP','TEMP','TMPDIR'):os.environ[key]=str(temp)
os.environ['LP_LEAF_TEST_CLANG']=str(P/'private/toolchain-unlinked-ucrt64-smoke-01/bin/clang.exe')
os.environ['PATH']=str(Path(os.environ['LP_LEAF_TEST_CLANG']).parent)+os.pathsep+os.environ.get('PATH','')
spec=importlib.util.spec_from_file_location('scalar_native_tests',S/'tests/test_lua_scalar_native.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.RUNTIME=R
records=[]
original_run=subprocess.run
def recording_run(*args,**kwargs):
    result=original_run(*args,**kwargs)
    if isinstance(result.stdout,str) and result.stdout.startswith('{'):
        value=json.loads(result.stdout)
        if 'native_abi_verified' in value:records.append(value)
    return result
subprocess.run=recording_run
with (O/'unittest.log').open('w') as log:
    result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(module.LuaScalarNativeTests))
report={'source_commit':'5480143','windows_native':True,'tests_run':result.testsRun,
        'skips':len(result.skipped),'passed':result.wasSuccessful() and result.testsRun==8 and not result.skipped,
        'cases':records,'native_game_started':False,'installed_lua_abi_verified':False,
        'runtime_source_sha256':{name:hashlib.sha256((R/name).read_bytes()).hexdigest() for name in ('cpu.h','dispatch.c','hostfn.c')},
        'scalar_source_sha256':{name:hashlib.sha256((S/'integration/karpur'/name).read_bytes()).hexdigest() for name in ('lp_lua_scalar_pilot.c','lp_lua_scalar_pilot.h','lp_lua_bridge_runtime.h')}}
(P/'reports/lua-scalar-native-fixture-01.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if not k.endswith('sha256')}),flush=True)
if not report['passed']:print((O/'unittest.log').read_text(),flush=True)
raise SystemExit(0 if report['passed'] else 1)
