"""Keep native asset decoding and background Blender authoring under one ordinary lease."""
from pathlib import Path
import subprocess

folder=Path(__file__).resolve().parent
commands=[
    [r'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe',str(folder/'decode_delibird_native.py')],
    [r'D:\Games\Paldea\pc-agent-20261114\private\tools\blender-4.5.16-windows-x64\blender.exe',
     '--background','--factory-startup','--disable-autoexec','--threads','2','--python-exit-code','1','--python',str(folder/'build_delibird_native.py')],
]
for command in commands:
    subprocess.run(command,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
