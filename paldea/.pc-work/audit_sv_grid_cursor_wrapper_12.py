"""Bound just the exact native GridPanel.GetCursorPos wrapper; no SDK function is called."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=Path(__file__).with_name('audit_sv_party_native_methods_07.py').read_text() if Path(__file__).with_name('audit_sv_party_native_methods_07.py').is_file() else (P/'mailbox/audit_sv_party_native_methods_07.py').read_text()
needle="selected=('f3ED070C9','f2C7B9325','fD5C83767','fFD034BC3');rows=[]";assert source.count(needle)==1
source=source.replace(needle,"selected=('f09FE563B',);rows=[]")
source=source.replace('reports/sv-party-native-method-audit-07.json','reports/sv-grid-cursor-wrapper-audit-12.json')
runner=P/'mailbox/audit_sv_grid_cursor_wrapper_native_12.py';runner.write_text(source)
runpy.run_path(str(runner),run_name='__main__')
