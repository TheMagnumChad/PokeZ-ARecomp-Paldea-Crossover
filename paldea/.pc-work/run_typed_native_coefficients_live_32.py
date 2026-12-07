"""Run the complete original coefficient chain in Violet through the verified closed initializer."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/typed_native_live_09b_template.py').read_text()
source=source.replace('typed-native-capture-runtime-09','typed-native-capture-runtime-31').replace('typed-native-capture-profile-09','typed-native-capture-profile-31')
for stem in ('image-envelope','fp-shape','disabled-selftest','fp-audit'):
    source=source.replace('typed-native-capture-'+stem+'-09.json','typed-native-capture-'+stem+'-31.json')
source=source.replace('typed-native-capture-live-09b','typed-native-coefficients-live-32').replace('typed-native-capture-live-replay-09b.json','typed-native-coefficients-live-replay-32.json')
source=source.replace('original_functions=12 original_instructions=519 gameplay=0 recorded_coefficients=7','original_functions=29 original_instructions=2069 gameplay=0 recorded_coefficients=0')
source=source.replace("'native_functions_per_evaluation':12,'original_instructions_per_evaluation':519,'native_own_catch_observation_included':True","'native_functions_per_evaluation':29,'original_instructions_per_evaluation':2069,'native_own_catch_observation_included':False")
source=source.replace("'recorded_coefficient_boundaries':7","'recorded_coefficient_boundaries':0")
runner=P/'mailbox/run_private_typed_native_coefficients_32.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')
