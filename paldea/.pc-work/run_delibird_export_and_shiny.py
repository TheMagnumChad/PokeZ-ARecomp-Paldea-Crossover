"""Keep the shiny preview and native LOD export serial under the same Blender lease."""
from pathlib import Path
import runpy

folder=Path(__file__).resolve().parent
for script in ('prepare_delibird_shiny.py','export_delibird_native_meshes.py'):
    runpy.run_path(str(folder/script),run_name='__main__')
