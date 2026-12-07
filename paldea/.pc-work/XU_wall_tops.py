"""XU r43: producer for wall-tops.json (XU_template_col.TOPS), which until now existed only as a file on this PC
(its producer was an inline script that is not recoverable; this rule is checked to be >= that file for every wall).

Per world-end wall row of VY's world-end-walls.tsv: the highest SV terrain heightfield texel within 800 m (xz) of the
wall's line (translation +- length/2 along its yaw), + 60 m, rounded to 0.1 m (the wall box then spans y -20 .. top, instead of SV's 2000 m face).
Reads only the player's SV heightfields (W4_area_import tile cache via XU_collider_error.hf_grid).
    XU_wall_tops.py OUT.json [WALLS.tsv]     (default WALLS = D:/Games/Paldea/temp/vy/world-end-walls.tsv)
    XU_wall_tops.py --compare               -> builds into memory and compares with D:/Games/Paldea/temp/xu/wall-tops.json
"""
import csv, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
RADIUS, MARGIN = 800.0, 60.0   # 800 m from the wall LINE: never below the lost r3x file (all 39 walls, max +283 m)
WALLS = Path('D:/Games/Paldea/temp/vy/world-end-walls.tsv')
REF = Path('D:/Games/Paldea/temp/xu/wall-tops.json')


def tops(walls=WALLS):
    import XU_collider_error as E
    rows = list(csv.DictReader(Path(walls).open(encoding='utf-8'), delimiter='\t'))
    pts = {r['name']: [float(v) for v in r['translation'].split(',')] for r in rows}
    seg = {}
    for r in rows:                     # wall line: translation +- length/2 along the wall's local x (yaw = rotation y)
        x, _, z = pts[r['name']]
        L = float(r['wall_box_size_xyz_offset'].split(',')[0])
        yaw = float(r['rotation_rad'].split(',')[1])
        ux, uz = np.cos(yaw), -np.sin(yaw)
        seg[r['name']] = (x, z, ux, uz, L / 2)
    best = {n: -np.inf for n in pts}
    step = 500.0 / 512
    for xx in range(10):
        for yy in range(10):
            tile = f'{xx:02}_{yy:02}'
            near = [n for n, (x, _, z) in pts.items()
                    if not (x + RADIUS + seg[n][4] < xx * 500 or x - RADIUS - seg[n][4] > xx * 500 + 500 or
                            -z + RADIUS + seg[n][4] < yy * 500 or -z - RADIUS - seg[n][4] > yy * 500 + 500)]
            if not near:
                continue
            try:
                g, x0, z0, n = E.hf_grid(tile)
            except Exception:
                continue
            gx = x0 + np.arange(n) * step
            gz = z0 + np.arange(n) * step
            for name in near:
                x, z, ux, uz, h = seg[name]
                dx, dz = gx[None, :] - x, gz[:, None] - z
                t = np.clip(dx * ux + dz * uz, -h, h)
                d2 = (dx - t * ux) ** 2 + (dz - t * uz) ** 2
                m = (d2 <= RADIUS * RADIUS) & (g > 0)
                if m.any():
                    best[name] = max(best[name], float(g[m].max()))
    return {n: round(v + MARGIN, 1) for n, v in best.items() if np.isfinite(v)}


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--compare']:
        mine, ref = tops(), json.loads(REF.read_text())
        diff = {k: (mine.get(k), ref.get(k)) for k in mine.keys() | ref.keys() if mine.get(k) != ref.get(k)}
        low = {k: (mine.get(k), v) for k, v in ref.items() if (mine.get(k) or 500.0) < v}
        print(json.dumps({'walls': len(mine), 'reference': len(ref), 'identical': not diff, 'lower_than_reference': low}))
    elif a:
        out = tops(a[1] if len(a) > 1 else WALLS)
        Path(a[0]).write_text(json.dumps(out, indent=1))
        print(a[0], len(out))
    else:
        raise SystemExit(__doc__)
