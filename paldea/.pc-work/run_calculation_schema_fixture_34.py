"""Validate the cloud schema-selection provider on Windows with installed public Cpu/FP headers."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/run_calculation_initializer_fixture_09.py').read_text()
source=source.replace('private/scalar-source-c2fc313','private/scalar-source-40c7db0').replace('private/calculation-initializer-fixture-09b','private/calculation-schema-fixture-34b')
source=source.replace('result.testsRun==7','result.testsRun==9').replace('calculation-initializer-native-fixture-09.json','calculation-schema-native-fixture-34.json')
source=source.replace("module=types.ModuleType('private_calculation_modes')","sys.path.insert(0,str(S))\nmodule=types.ModuleType('private_calculation_modes')")
source=source.replace("'fixture_header_location_only_adapted':True","'fixture_header_location_and_import_root_only_adapted':True")
runner=P/'mailbox/run_native_schema_fixture_34.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
