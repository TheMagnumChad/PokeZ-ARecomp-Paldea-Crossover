"""Validate Task041's existing provider on Windows using actual installed public Cpu/FP headers."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/run_calculation_initializer_fixture_09.py').read_text()
for old,new in {
    'private/scalar-source-c2fc313':'private/window-source-5755364',
    'private/calculation-initializer-fixture-09b':'private/calculation-window-fixture-64',
    'result.testsRun==7':'result.testsRun==13',
    'calculation-initializer-native-fixture-09.json':'calculation-window-native-fixture-64.json',
    "'fixture_header_location_only_adapted':True":"'fixture_header_location_and_import_root_only_adapted':True",
}.items():
    assert source.count(old)==1,(old,source.count(old));source=source.replace(old,new)
needle="module=types.ModuleType('private_calculation_modes')";assert source.count(needle)==1
source=source.replace(needle,"sys.path.insert(0,str(S))\n"+needle)
runner=P/'mailbox/run_native_calculation_window_fixture_64.py'
runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
