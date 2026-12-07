"""Bounded exact native Point.GetX/GetY registration/body audit after actual returned-point membership proof."""
import json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
assert json.loads((P/'reports/party-grid-cursor-point-metadata-14.json').read_text())['passed']
source=(P/'mailbox/audit_sv_party_native_methods_07.py').read_text()
needle="selected=('f3ED070C9','f2C7B9325','fD5C83767','fFD034BC3');rows=[]";assert source.count(needle)==1
source=source.replace(needle,"selected=('fCCBD9548','fBBBAA5DE');rows=[]")
source=source.replace('reports/sv-party-native-method-audit-07.json','reports/sv-point-accessors-native-audit-15.json')
runner=P/'mailbox/audit_sv_point_accessors_native_15.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
