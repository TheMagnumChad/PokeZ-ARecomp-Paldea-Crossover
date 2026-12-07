"""VY: vy65-sea-floor-matched = vy28's open-sea floor at the SEABED height of the seam instead of 1 m under the surface.
The open ocean meets the tile waters at the grid's north edge (z = -500), where the seabed is flat y 0.0 (all 513 texels
of 05_01..09_01, the only sea-edge tiles), so the tile water there is 27 m deep. vy28's floor at y 26 made the open sea
1 m deep next to 27 m of tile water: a depth (tint) step at the seam. Same depth -> same water colour across the seam.
Same files/paths as vy28 (replaces it; mount one or the other). Usage: VY_sea_floor_matched.py OUT_DIR | --check
"""
import hashlib, json, sys
from pathlib import Path
import VY_sea_floor as S

S.FLOOR_Y = 0.0

if __name__ == '__main__':
    f, rep = S.files()
    print(rep, len(f), 'files, floor y', S.FLOOR_Y)
    if sys.argv[1:] not in ([], ['--check']):
        root = Path(sys.argv[1]); assert not root.exists(); rows = {}
        for rel, body in f.items():
            d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
            rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
        (root / 'vy65-sea-floor-matched.json').write_text(json.dumps({'src': 'VY_sea_floor_matched.py', 'files': rows}, indent=1))
        print(root)
