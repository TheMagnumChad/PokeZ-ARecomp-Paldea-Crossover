"""W4D: which Euler convention does Trinity use for SceneObject rotation? (read-only, static)
For multi-axis rotated SV cliff/rock roots, transform the model vertices with each candidate convention and
measure the fit against SV's own heightfield (artists seat cliffs on the terrain): median |y - h| of the
vertices within 3 units of the terrain under the best convention, share of vertices below terrain by > 2,
and the height error at the mesh's lowest-boundary ring. Usage: W4D_euler.py <area> <part> [max roots]"""
import json, os, sys
from math import cos, sin
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def axis(k, a):
    c, s = cos(a), sin(a)
    if k == 'X':
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if k == 'Y':
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def rot(order, r):
    """order = application order to the point, e.g. 'XYZ' -> R = Rz Ry Rx (W4_collider_convert's current one)."""
    m = np.eye(3)
    for k in order:
        m = axis(k, r['XYZ'.index(k)]) @ m
    return m


ORDERS = ('XYZ', 'ZYX', 'YXZ', 'ZXY', 'XZY', 'YZX')


def main(area, part, limit=12):
    import W4D_probe as P
    import W4D_dlc_world as D
    from W4V_water import mesh, pos_col
    rows = []
    votes = {o: 0 for o in ORDERS}
    for key, r in P.roots(area, part).items():
        if not r['models'] or not any(k in r['models'][0] for k in ('cliff', 'rock', 'ground_un')):
            continue
        m = r['models'][0]
        chain = r['chains'][m]
        if len(chain) != 1:
            continue
        s, rr, t = chain[0]
        if sum(abs(a) > 0.02 for a in rr) < 2 or abs(rr[0]) + abs(rr[2]) < 0.05:
            continue
        pts = np.concatenate([sh['attrs'][:, pos_col(sh):pos_col(sh) + 3] for sh in mesh(m)['shapes']])
        pts = pts[:: max(1, len(pts) // 4000)] * np.array(s)
        res = {}
        for o in ORDERS:
            w = pts @ rot(o, rr).T + np.array(t)
            h = []
            for x, z in w[:, [0, 2]]:
                try:
                    h.append(D.sample(area, x, z)['y'])
                except Exception:
                    h.append(np.nan)
            d = w[:, 1] - np.array(h)
            d = d[~np.isnan(d)]
            near = np.abs(d) < 3
            res[o] = {'below2': round(float((d < -2).mean()), 3), 'near3': round(float(near.mean()), 3),
                      'p10': round(float(np.percentile(d, 10)), 2)}
        best = max(ORDERS, key=lambda o: res[o]['near3'] - res[o]['below2'])
        votes[best] += 1
        rows.append({'model': os.path.basename(m), 'rot': [round(a, 3) for a in rr], 'best': best,
                     'XYZ': res['XYZ'], 'ZYX': res['ZYX'], 'best_res': res[best]})
        if len(rows) >= limit:
            break
    print(json.dumps({'votes': votes, 'rows': rows}, indent=0))


if __name__ == '__main__':
    import violet_scene_compose as vc, tools.trinity_resource_metadata as trm
    vc.OBJECT_LIMIT, vc.NODE_LIMIT = 1 << 18, 1 << 21
    trm.MAX_OBJECTS = 1 << 18
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 12)
