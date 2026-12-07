"""Audit the final enabled-proof but default-off native enum image and all declared helper/FP extents."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/audit_typed_native_image_09.py').read_text()
for old,new in {
    'private/typed-native-capture-runtime-09':'private/native-enum-runtime-100',
    'typed-native-capture-preparation-build-09.json':'native-enum-runtime-build-100.json',
    'typed-native-capture-image-envelope-09.json':'native-enum-image-envelope-99.json',
    'private/typed-native-capture-fp-09':'private/native-enum-fp-99',
    'typed-native-capture-fp-shape-09.json':'native-enum-fp-shape-99.json',
    'typed-native-capture-disabled-selftest-09.json':'native-enum-disabled-selftest-99.json',
    "'native_original_functions_in_donor_section':12":"'native_original_functions_in_donor_section':32",
    "'native_functions':12":"'native_functions':32",
    "LP_CALCULATION_INIT='0',LP_SCALAR_PILOT='0'":"LP_CALCULATION_INIT='0',LP_CALCULATION_WINDOW='0',LP_CALCULATION_OBSERVE='0',LP_CALCULATION_ARGUMENT_RETURN='0',LP_SCALAR_PILOT='0'",
}.items():
    assert source.count(old)==1,(old,source.count(old));source=source.replace(old,new)
# Audit every original donor function actually staged, retaining all other whole-section/reuse checks.
start=source.index('native=(0x447400,');end=source.index('\nfor offset in native:',start)
native=(P/'private/native-enum-runtime-100/runtime/lp_calculation_backend/native.inc').read_text()
import re
names=re.findall(r'^void lp_za_f_([0-9a-f]+)\(Cpu \*c\) \{',native,re.M)
assert len(names)==len(set(names))==32
offsets=tuple(int(name,16)-0x7000000000 for name in names)
source=source[:start]+'native='+repr(offsets)+source[end:]
source=source.replace("'lp_calculation_init','lp_calculation_process'",
    "'lp_lua_scalar_observe_current','lp_calculation_init','lp_calculation_process'")
runner=P/'mailbox/audit_private_native_enum_image_99.py'
assert not runner.exists();runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
