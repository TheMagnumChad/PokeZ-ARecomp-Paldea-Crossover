"""Check new window contract/hash staging on Windows with authored fixtures and private public-code copies."""
import json,os,sys,types,unittest
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
S=P/'private/window-source-5755364'
O=P/'private/window-preparer-fixture-69';assert not O.exists();O.mkdir()
temp=O/'temp';temp.mkdir()
for name in ('TEMP','TMP','TMPDIR'):os.environ[name]=str(temp)
sys.path.insert(0,str(S))
source_path=S/'tests/test_prepare_lua_calculation.py'
source=source_path.read_text()
for old,new in {
    '(ROOT / "KarPur/runtime/lua_mod.c")':'(Path('+repr(str(P/'private/frame-probe-01/runtime/lua_mod.c'))+'))',
    '(ROOT / "KarPur/LICENSE")':'(Path('+repr(str(P/'private/frame-probe-01/licenses/KarPur-LICENSE'))+'))',
}.items():
    assert source.count(old)==1,(old,source.count(old));source=source.replace(old,new)
module=types.ModuleType('private_window_preparer')
module.__file__=str(source_path)
exec(compile(source,str(source_path),'exec'),module.__dict__)
names=(
    'test_exact_separate_window_contract_preserves_disabled_modes_and_immutable_pairing',
    'test_window_proofs_cannot_inherit_initializer_or_change_schema_backend_pair',
    'test_window_header_pairing_and_proof_file_drift_refuse',
    'test_partial_window_proofs_remain_individually_false_without_replacing_backend_proof',
)
suite=unittest.TestSuite(module.PrepareLuaCalculationTests(name) for name in names)
schema_path=S/'tests/test_calculation_schema.py'
schema=types.ModuleType('private_window_schema');schema.__file__=str(schema_path)
exec(compile(schema_path.read_text(),str(schema_path),'exec'),schema.__dict__)
suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(schema))
with (O/'unittest.log').open('w') as out:
    result=unittest.TextTestRunner(stream=out,verbosity=2).run(suite)
report={'passed':result.wasSuccessful() and result.testsRun==9 and not result.skipped,
    'tests_run':result.testsRun,'skips':len(result.skipped),
    'authored_fixture_only':True,'game_or_installed_archive_access':False,
    'submodule_public_code_read_locations_only_adapted':True,'runtime_modes_enabled':False}
(P/'reports/window-preparer-fixture-69.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
if not report['passed']:print((O/'unittest.log').read_text(),flush=True)
assert report['passed']
