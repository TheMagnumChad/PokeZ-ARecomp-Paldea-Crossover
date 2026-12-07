"""Keep native control reads and candidate table construction in one serial lease."""
from pathlib import Path
import runpy

folder=Path(__file__).resolve().parent
for name in ('probe_delibird_native_controls.py','add_delibird_form_data.py'):
    runpy.run_path(str(folder/name),run_name='__main__')
