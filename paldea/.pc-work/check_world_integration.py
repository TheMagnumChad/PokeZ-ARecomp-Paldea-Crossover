"""Run the short offline scene and persistence checks under one shared lease."""
from pathlib import Path
import subprocess
import sys

controls = Path(__file__).resolve().parent
tera = Path(r'D:\Games\Paldea\Tera\Tera-Setup\python\python.exe')
checks = (
    (sys.executable, 'za_native_archive_audit.py', [], 20),
    (str(tera), 'violet_scene_dependencies.py', [], 22),
    (str(tera), 'violet_scene_registration.py', [], 15),
    (sys.executable, 'continuity_receipt.py', ['--self-test'], 5),
)
if sys.argv[1:] == ['--followup']:
    checks = (checks[0], (str(tera), 'violet_scene_registration.py', ['--generic'], 15))
failed = []
for interpreter, script, args, deadline in checks:
    print(f'Checking {script}', flush=True)
    try:
        subprocess.run([interpreter, '-B', str(controls / script), *args], cwd=controls.parent,
                       timeout=deadline, check=True, creationflags=subprocess.CREATE_NO_WINDOW,
                       stdout=sys.stdout, stderr=sys.stderr)
    except (OSError, subprocess.SubprocessError) as error:
        failed.append(script)
        print(error, flush=True)
raise SystemExit(bool(failed))
