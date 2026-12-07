"""XU: Mesagoza square inlay (objects_un_c01tile01): is its collider offset SV's design or our conversion?
At the tile's visual-top sample points: ours = walkable collider (index v2) nearest the visual top; SV = the SV town
scenes' own collision triangles (W4Town_towns.discover('c01') -> W4C scene_col_refs -> local_triangles, world).
    XU_tile_inlay.py   -> mean/min/max of (ours - visual), (SV - visual) in cm
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4C_ground_models as C  # noqa: E402
import W4Town_towns as WT  # noqa: E402
import XU_npc_heights4 as N4  # noqa: E402
import XU_town_col_error as TC  # noqa: E402


def sv_tris():
    out = []
    for body in WT.discover(('c01',))['c01'].values():
        refs = C.scene_col_refs(body)[0]
        tris = C.local_triangles(sorted({p for p, _ in refs}))
        for p, m in refs:
            t = tris[p][0]
            if len(t):
                out.append((t.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]).reshape(-1, 3, 3))
    return np.concatenate(out)


if __name__ == '__main__':
    pts = []
    for rel in TC.scene_paths():
        if 'p1_nc01' not in rel:
            continue
        for trmdl, pose in TC.placements(rel):
            if not trmdl.endswith('objects_un_c01tile01.trmdl'):
                continue
            t = TC.place(TC.model_tris(trmdl), pose)
            lo, hi = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
            gx, gz = np.meshgrid(np.arange(lo[0], hi[0], 0.25), np.arange(lo[2], hi[2], 0.25))
            v = TC.visual_top(t, gx.ravel(), gz.ravel())
            ok = np.isfinite(v)
            pts += list(zip(gx.ravel()[ok], gz.ravel()[ok], v[ok]))
    sv = sv_tris()
    ours, svd = [], []
    for x, z, v in pts:
        o = [h for h, ny in N4.hits(x, z, v - 1, v + 1) if ny >= N4.COS_WALK]
        s = [h for h, ny in C.surfaces(x, z, sv) if abs(h - v) <= 1]
        if o:
            ours.append(min(o, key=lambda h: abs(h - v)) - v)
        if s:
            svd.append(min(s, key=lambda h: abs(h - v)) - v)
    f = lambda a: (len(a), *(round(float(q) * 100, 2) for q in (np.mean(a), np.min(a), np.max(a)))) if a else (0,)  # noqa: E731
    print('samples', len(pts), 'ours - visual (n, mean, min, max cm)', f(ours), 'SV - visual', f(svd))
