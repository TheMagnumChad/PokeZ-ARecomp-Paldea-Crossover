"""XU: the 3 failing walk paths (T04path02, T04path06, C02Middlepath07): each bad 0.5 m sample vs SV's own navmesh.

For every sample that fails XU_npc_paths_build2.leg_bad (step > 0.4 m, blocked at body height, off walkable) print
the collider surfaces and SV's navmesh heights (p1_wrlv trnm sections near the path). Verdict per sample:
  nav_smooth   SV navmesh is continuous there (|nav step| <= 0.4) -> our collider is too rough: refine the tile
  nav_step     SV navmesh itself steps > 0.4 (stairs/ledge) -> needs a higher step limit or a route around
  nav_none     no SV navmesh there -> SV walkers never walk here either (SV path crosses non-nav: drop that leg)
Writes D:/Games/Paldea/temp/xu/path-fails.tsv.
"""
import math, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XU_npc_paths as P  # noqa: E402
import XU_npc_paths_build2 as B  # noqa: E402
import XU_npc_heights4 as N4  # noqa: E402

NAMES = ('T04path02', 'T04path06', 'C02Middlepath07')
OUT = Path('D:/Games/Paldea/temp/xu/path-fails.tsv')
STEP = B.STEP


def nav_sections(box):
    import UI_navmesh as U
    tg = U.H.Tagfile(U.sv_member(U.SV_AREAS['p1_wrlv'][0]))
    keep = []
    for uid, item in enumerate(U.sv_navs(tg)):
        if not isinstance(tg.decode_item(item, depth=1)[0]['faces'], dict):
            continue
        m = U.read_mesh(tg, item)
        v = np.array(m.verts)
        if len(v) and v[:, 0].min() <= box[2] and v[:, 0].max() >= box[0] and v[:, 2].min() <= box[3] \
                and v[:, 2].max() >= box[1]:
            keep.append(m)
    return keep


def nav_h(meshes, x, z):
    import XA_navmesh as X
    return sorted(h for m in meshes for h in X.height_at(m, x, z))


def samples(pts):
    out, prev = [], pts[0][1]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / 0.5))
        for k in range(1, n + 1):
            f = k / n
            px, pz = a[0] + (b[0] - a[0]) * f, a[2] + (b[2] - a[2]) * f
            hs = [h for h, ny in N4.hits(px, pz, prev - 1.0, prev + STEP) if ny >= N4.COS_WALK]
            if not hs:
                out.append((px, pz, prev, None, 'off_walkable'))
                continue
            h = max(hs)
            why = [w for w, c in (('blocked', bool(N4.hits(px, pz, h + STEP, h + 1.8))),
                                  ('step', abs(h - prev) > STEP)) if c]
            if why:
                out.append((px, pz, prev, h, '+'.join(why)))
            prev = h
    return out


def main():
    rows = [r for r in B.checked(['T04', 'C02']) if r['name'] in NAMES]
    lines = ['path\tx\tz\tprev_y\tcol_y\tfail\tcollider_surfaces\tsv_nav_heights\tverdict']
    for r in rows:
        pts = r['points']
        out = (pts + pts[-2::-1]) if not r['closed'] else pts + [pts[0]]
        bad = samples(out)
        xs = [p[0] for p in bad] or [0]; zs = [p[1] for p in bad] or [0]
        meshes = nav_sections((min(xs) - 5, min(zs) - 5, max(xs) + 5, max(zs) + 5)) if bad else []
        for px, pz, prev, h, why in bad:
            surf = sorted({round(s, 2) for s, ny in N4.hits(px, pz, prev - 3, prev + 3)})
            nav = [round(v, 2) for v in nav_h(meshes, px, pz)]
            near = [v for v in nav if abs(v - prev) <= 3]
            if not near:
                verdict = 'nav_none'
            else:
                verdict = 'nav_smooth' if min(abs(v - prev) for v in near) <= STEP else 'nav_step'
            lines.append('\t'.join(map(str, [r['name'], round(px, 2), round(pz, 2), round(prev, 2),
                                            '' if h is None else round(h, 2), why, surf, nav, verdict])))
    OUT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(OUT, len(lines) - 1)


if __name__ == '__main__':
    main()
