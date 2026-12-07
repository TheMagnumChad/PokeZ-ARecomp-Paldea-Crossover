import json
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
s=Path(__file__).with_name('prepare_build_scalar_runtime_01.py').read_text()
s=s.replace('scalar-source-5480143','scalar-source-d56f3fc').replace('lua-scalar-runtime-01','lua-scalar-abi-runtime-02')
s=s.replace('scalar-profile-01','scalar-abi-profile-02').replace('lua-scalar-native-fixture-01.json','lua-scalar-abi-native-fixture-02.json')
s=s.replace("m=prepare(P/'private/frame-probe-01/manifest.json',S,O)", "m=prepare(P/'private/frame-probe-01/manifest.json',S,O,abi=P/'private/scalar-abi-candidate-01.json')")
s=s.replace("'5480143'","'d56f3fc'").replace('lua-scalar-runtime-preparation-build-01.json','lua-scalar-abi-runtime-preparation-build-02.json')
runner=P/'mailbox/prepare_build_scalar_abi_runtime_02.py';runner.write_text(s)
fixture=P/'mailbox/run_scalar_abi_fixture_02.py'
wrapper=P/'mailbox/run_scalar_abi_fixture_build_02.py'
wrapper.write_text('import subprocess,sys\nfrom pathlib import Path\nP=Path('+repr(str(P))+')\nfor name in ("run_scalar_abi_fixture_02.py","prepare_build_scalar_abi_runtime_02.py"):\n r=subprocess.run([sys.executable,str(P/"mailbox"/name)])\n if r.returncode:raise SystemExit(r.returncode)\n')
spec={'cwd':str(P),'timeout_seconds':780,
      'purpose':'Native Windows readonly ABI/mode fixtures then build separate unverified observation overlay, strict provider syntax, all404-object reuse guard, no game or registration',
      'label':'paldea-lua-scalar-abi-build-20261115-a','command':[r'C:\Games\Paldea\KarPur\python\python.exe',str(wrapper)]}
(P/'mailbox/lua-scalar-abi-build-spec-02.json').write_text(json.dumps(spec,indent=2)+'\n')
print('prepared native readonly ABI fixtures and separate disabled overlay build')
