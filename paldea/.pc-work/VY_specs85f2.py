"""VY: vhn-85f2 = vhn-85c2 - vy33-lod - vy58-mat-compose + vy61-lod-route + vy62-mat-route (they supersede vy33/vy58 on
the court tiles: same rules, route-wide) + vy64-far-always (SV's xl band always loaded), captures f08900/f09500/f10200
plus f09300/f09700 (camera turns of the free walk: sea / inland, by the input timeline), VH_PROFILE over the battle."""
import json
from pathlib import Path
from LEAD_clone_vh import clone

assert not Path('D:/Games/Paldea/temp/vh/vhn-85f2-spec.json').exists()
spec = clone('85c2', '85f2', 'VY 85f2: 85c2 with vy61/vy62 (route LOD + materials, replacing vy33/vy58) + vy64-far-always (SV 3135-unit '
             'band, 13 tiles, 21 models, always loaded). Expect: f08900 sea to the horizon as 85c2; f09300/f09500/f09700/f10200 '
             'distant landmarks of the xl band visible map-wide (not only inside the 3x3 window); draws +~20-40; profile over '
             'the battle for depth passes A/B vs 85c2.', drop=['vy33-lod', 'vy58-mat-compose'],
             add=['vy61-lod-route/vy61-lod-route.json', 'vy62-mat-route/vy62-mat-route.json', 'vy64-far-always/vy64-far-always.json'],
             env={'VH_PROFILE': '12300:13700'})
s = json.loads(Path(spec).read_text())
for plan in {s['command'][-1], s['command'][-1].replace('/snap-fc7562ebc9/', '/')}:
    p = Path(plan)
    if p.exists():
        d = json.loads(p.read_text())
        f = [x for x in d['capture_frames'] if x not in (12520, 12580)] + [9300, 9700]
        d['capture_frames'] = sorted(set(f))[:18]; p.write_text(json.dumps(d))
print(spec)
