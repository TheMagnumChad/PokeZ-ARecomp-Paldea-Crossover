"""Run the cached data inspection and Blender save serially within one ordinary lease."""
from pathlib import Path
import subprocess
import sys

folder = Path(__file__).resolve().parent
subprocess.run([sys.executable,str(folder/'inspect_delibird_form_tables.py')],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
subprocess.run([r'D:\Games\Paldea\pc-agent-20261114\private\tools\blender-4.5.16-windows-x64\blender.exe',
                '--background','--factory-startup','--disable-autoexec','--threads','2','--python-exit-code','1',
                '--python',str(folder/'prepare_delibird_animation_rig.py')],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
