"""Read English battle text from the private replay frames."""

from base64 import b64encode
import json
import os
from pathlib import Path
import re
import subprocess


def frame_text(paths):
    powershell = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    script = Path(__file__).with_name('UP_frame_text.ps1')
    command = b64encode(script.read_text(encoding='utf-8').encode('utf-16-le')).decode('ascii')
    result = subprocess.run([str(powershell), '-NoProfile', '-NonInteractive', '-EncodedCommand', command],
                            input=json.dumps([str(path) for path in paths]), encoding='utf-8',
                            capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=60)
    if result.returncode or len(result.stdout) > 50000:
        raise ValueError('The local OCR could not read the private trainer-battle frames')
    rows = json.loads(result.stdout)
    if len(rows) != len(paths):
        raise ValueError('The trainer-battle frame series is incomplete')
    return [row['text'] for row in rows]


def rendered_evidence(run, plan, trainer_name):
    frames = plan['capture_frames']
    paths = [run / f'data/build/frames/frame_{frame:05}.png' for frame in frames]
    rendered = dict(zip(frames, frame_text(paths), strict=True))
    challenge = next((frame for frame, text in rendered.items()
                      if re.search(rf'\bchallen.{{0,5}}\s+by\s+{re.escape(trainer_name)}\b', text, re.I)), None)
    faint = next((frame for frame, text in rendered.items()
                  if re.search(r'\bSquawkabi[li1]{2}y\s+fainted\b', text, re.I)), None)
    return {'challenge_frame': challenge, 'faint_frame': faint}
