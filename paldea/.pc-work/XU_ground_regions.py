"""XU: region-qualified ground index (Kitakami, Blueberry, Area Zero) with the XU_ground API.

    snap(region, x, z, y, tol=0.5) -> (y', 'collider' | 'no collider' | 'no index')
    surfaces(region, x, z, lo_y, hi_y) -> [(height, normal_y)]
    tile(region, x, z) -> 'XX_YY'  (DLC: floor(x/500), floor(-z/500); Area Zero: Paldea's frame)
Regions: 'kitakami' (p1_dk1b; ground = its sealed base p1_dlc1, same tiles/donors), 'blueberry' (p1_db2b; base
p1_dlc2), 'areazero' (p1_az0b-uv01, Paldea frame). 'paldea' delegates to XU_ground. A region never falls back to
another region's colliders: a point outside the region's index is 'no index'.
Build:  XU_ground_regions.py index REGION [--limit N]   -> D:/Games/Paldea/temp/xu/col-index-REGION.json
"""
import json, os, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
W4 = Path('D:/Games/Paldea/pc-agent-20261114/private/claude2/w4-staging')
OUT = Path('D:/Games/Paldea/temp/xu')
STAGES = {'kitakami': W4 / 'p1_dlc1', 'blueberry': W4 / 'p1_dlc2', 'areazero': W4 / 'p1_az0b-uv01'}
COS_WALK = float(np.cos(np.radians(45)))


def index_path(region):
    return OUT / f'col-index-{region}.json'


def index(region, limit=None):
    import XA_col_attr as A
    files = sorted((STAGES[region] / 'overlay').glob('mods/*/romfs/field_graphic/**/*.trcol'))[:limit]
    out, bad, t0 = {}, 0, time.time()
    for f in files:
        try:
            v = np.array(A.block_verts(f.read_bytes()))
        except Exception:
            bad += 1
            continue
        out[f.as_posix()] = [round(float(x), 3) for x in (*v.min(0), *v.max(0))]
    if limit is None:
        index_path(region).write_text(json.dumps(out))
    return len(out), bad, round(time.time() - t0, 1)


_IDX, _TRIS = {}, {}


def surfaces(region, x, z, lo_y, hi_y):
    if region == 'paldea':
        import XU_ground
        return XU_ground.surfaces(x, z, lo_y, hi_y)
    import XU_court_heights as H
    if region not in _IDX:
        d = json.loads(index_path(region).read_text()); keys = list(d); b = np.array([d[k] for k in keys])
        _IDX[region] = (keys, b[:, :3], b[:, 3:])
    keys, lo, hi = _IDX[region]
    m = (lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 2] <= z) & (hi[:, 2] >= z) & (lo[:, 1] <= hi_y) & (hi[:, 1] >= lo_y)
    out = []
    for i in np.nonzero(m)[0]:
        k = keys[i]
        if k not in _TRIS:
            _TRIS[k] = H.col_tris(Path(k))
        t = _TRIS[k]
        t = t[(t[..., 0].min(1) <= x) & (t[..., 0].max(1) >= x) & (t[..., 2].min(1) <= z) & (t[..., 2].max(1) >= z)]
        for tri in t:
            h = H.top([tri], x, z)
            if h is None or not lo_y <= h <= hi_y:
                continue
            n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            out.append((float(h), abs(float(n[1] / max(np.linalg.norm(n), 1e-12)))))
    return out


def covered(region):
    """(x0, z0, x1, z1) of the region's index: a point outside is 'no index', never another region."""
    surfaces(region, 0, 0, 0, 0)
    _, lo, hi = _IDX[region]
    return float(lo[:, 0].min()), float(lo[:, 2].min()), float(hi[:, 0].max()), float(hi[:, 2].max())


def snap(region, x, z, y, tol=0.5):
    if region == 'paldea':
        import XU_ground
        return XU_ground.snap(x, z, y, tol)
    if not index_path(region).exists():
        return y, 'no index'
    x0, z0, x1, z1 = covered(region)
    if not (x0 <= x <= x1 and z0 <= z <= z1):
        return y, 'no index'
    walk = [h for h, ny in surfaces(region, x, z, y - 2.0, y + 1.5) if ny >= COS_WALK]
    near = [h for h in walk if h <= y + tol] or walk
    if not near:
        return y, 'no collider'
    return round(float(min(near, key=lambda h: abs(h - y))), 3), 'collider'


def tile(region, x, z):
    import math
    return f'{math.floor(x / 500):02}_{math.floor(-z / 500):02}'


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['index']:
        lim = int(a[a.index('--limit') + 1]) if '--limit' in a else None
        print(a[1], index(a[1], lim))
    else:
        raise SystemExit(__doc__)
