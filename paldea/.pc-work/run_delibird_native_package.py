"""Encode checked meshes and register the native form in private staging, serially."""
from pathlib import Path
import runpy

folder=Path(__file__).resolve().parent
for name in ('register_delibird_mega.py','build_delibird_native_assets.py'):
    runpy.run_path(str(folder/name),run_name='__main__')
