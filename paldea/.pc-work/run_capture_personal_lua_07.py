"""Four twelve-function native capture requests through the bounded, already-proved Lua initializer route."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/run_native_capture_lua_live_04.py').read_text()
for old,new in {
    'private/native-capture-lua-replay-04':'private/native-capture-personal-lua-replay-07',
    'private/native-capture-lua-runtime-04':'private/native-capture-personal-lua-runtime-07',
    'private/native-capture-lua-profile-04':'private/native-capture-personal-lua-profile-07',
    'native-capture-lua-native-image-envelope-04.json':'native-capture-personal-lua-native-image-envelope-07.json',
    'native-capture-lua-native-fp-shape-04.json':'native-capture-personal-lua-native-fp-shape-07.json',
    'native-capture-lua-disabled-selftest-04.json':'native-capture-personal-lua-disabled-selftest-07.json',
    'native-capture-lua-native-fp-audit-04.json':'native-capture-personal-lua-native-fp-audit-07.json',
    'native-capture-lua-live-replay-04.json':'native-capture-personal-lua-live-replay-07.json',
    'calls=4 original_functions=8 original_instructions=406':'calls=4 original_functions=12 original_instructions=519',
    "'native_functions_per_request':8":"'native_functions_per_request':12",
    "'actual_native_instructions_per_request':406":"'actual_native_instructions_per_request':519",
    "'item_personal_and_target_facade_fixtures_remain':True":"'target_and_parameter_fields_from_native_observation':True,'bounded_reconstructed_personal_store_remains':True,'native_personal_scalar_delegate_removed':True"}.items():
    assert old in source,old
    source=source.replace(old,new)
runner=P/'mailbox/run_capture_personal_lua_live_07.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
