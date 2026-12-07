"""Run the private ABI build, Lua owner preparation and complete image audit under one lease."""
import runpy
from pathlib import Path
P = Path(r'D:\Games\Paldea\pc-agent-20261114')
for name in ('prepare_argument_return_runtime_91.py','prepare_argument_return_owner_91.py',
             'audit_argument_return_image_92.py'):
    runpy.run_path(str(P/'mailbox'/name),run_name='__main__')
