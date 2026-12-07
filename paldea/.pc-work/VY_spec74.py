"""VY 74a: landmass capture. 73d's env (current terrain stack) with vhn-34d's terrain plan (arrival + camera sweep, stop
10660) and a capture every 100 frames from f8900 so every heading of the sweep is on file (minimap cone = heading)."""
import json
from pathlib import Path
from LEAD_clone_vh import clone

if __name__ == '__main__':
    out = Path(clone('73d', '74a', 'VY 74a landmass capture: 73d env + 34d terrain plan, captures every 100 f from 8900 through '
                     'the camera sweep (no battle). Purpose: locate the landmass / sea stacks by minimap heading per frame.'))
    s = json.loads(out.read_text()); plan_path = Path(s['command'][-1]); plan = json.loads(plan_path.read_text())
    p34 = json.loads(Path(json.loads(Path('D:/Games/Paldea/temp/vh/vhn-34d-spec.json').read_text())['command'][-1]).read_text())
    for k in ('input', 'stop_frame', 'vh_readout'):
        if k in p34: plan[k] = p34[k]
    plan['capture_frames'] = list(range(8900, 10601, 100))
    plan_path.write_text(json.dumps(plan))
    print(out, plan['stop_frame'], len(plan['capture_frames']))
