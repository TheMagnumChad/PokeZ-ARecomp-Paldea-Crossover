"""Audit the default-off final image and prepare matched private owners under the shared lease."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
for name in ('audit_native_enum_image_99.py','prepare_native_enum_owner_102.py'):
    runpy.run_path(str(P/'mailbox'/name),run_name='__main__')
