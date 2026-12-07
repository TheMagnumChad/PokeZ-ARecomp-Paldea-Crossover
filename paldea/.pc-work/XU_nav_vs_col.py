"""XU: does helper XA's navmesh (SV ter_navmesh re-emitted, private/xa-nav-poco-01) agree with the port's walkable
colliders (XU_npc_heights4 index v2: refined col-02/03/04 + store + xu-world-col-03)?
  1 navmesh -> collider: each navmesh face centroid (not the tag-2 sea plane at y 27.0) against the walkable collider
    surface nearest it within +-2 m: |dy| histogram, 'no walkable collider' count (navmesh over a hole / structure top)
  2 collider -> navmesh: a 4 m grid of walkable collider tops (land above the sea plane) with no navmesh face within 0.5 m
    vertically = ground a walker/wild Pokemon can stand on but cannot path over.
    XU_nav_vs_col.py [STAGE_DIR] [--every N]  -> D:/Games/Paldea/temp/xu/nav-vs-col.json
"""
import json, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import UI_navmesh as U  # noqa: E402
import XU_npc_heights4 as N4  # noqa: E402

OUT = Path('D:/Games/Paldea/temp/xu/nav-vs-col.json')
SEA = 27.0


def faces_of(stage):
    man = json.loads((stage / 'xa-manifest.json').read_text(encoding='utf-8'))
    ov = json.loads((stage / 'xa-overlay.json').read_text(encoding='utf-8'))
    rel = next(r for r in ov['files'] if r.endswith('.trnm'))
    tris = []
    for p in U.parts_from_stock_sections((stage / 'romfs' / rel).read_bytes()):
        v = p['verts']
        for start, _, n, _ in p['faces']:
            pts = [v[p['edges'][start + k][0]][:3] for k in range(n)]
            tris += [(pts[0], pts[k], pts[k + 1]) for k in range(1, n - 1)]
    return man['tiles'], tris


def bucket(tris, cell=8.0):
    g = {}
    for t in tris:
        xs, zs = [p[0] for p in t], [p[2] for p in t]
        for i in range(int(min(xs) // cell), int(max(xs) // cell) + 1):
            for j in range(int(min(zs) // cell), int(max(zs) // cell) + 1):
                g.setdefault((i, j), []).append(t)
    return lambda x, z: [h for t in g.get((int(x // cell), int(z // cell)), ()) if (h := U._tri_height(x, z, *t)) is not None]


def main(stage, every):
    tiles, tris = faces_of(stage)
    nav_at = bucket(tris)
    land = [t for t in tris if not all(abs(p[1] - SEA) < 0.01 for p in t)]
    dy, none, worst = Counter(), 0, []
    for t in land[::every]:
        cx, cy, cz = (sum(p[i] for p in t) / 3 for i in range(3))
        hs = [h for h, ny in N4.hits(cx, cz, cy - 2.0, cy + 2.0) if ny >= N4.COS_WALK]
        if not hs:
            none += 1
            continue
        d = min((h - cy for h in hs), key=abs)
        dy[min(int(abs(d) / 0.1), 20)] += 1          # 0.1 m bins, >=2 m in the last
        if abs(d) > 0.5:
            worst.append((round(abs(d), 2), round(cx, 1), round(cy, 2), round(cz, 1)))
    gaps, grid = [], 0
    xs = [p[0] for t in land for p in t]
    zs = [p[2] for t in land for p in t]
    x = min(xs)
    while x < max(xs):
        z = min(zs)
        while z < max(zs):
            tops = [h for h, ny in N4.hits(x, z, SEA + 0.2, 400.0) if ny >= N4.COS_WALK]
            if tops:
                grid += 1
                h = max(tops)
                if not any(abs(n - h) <= 0.5 for n in nav_at(x, z)):
                    gaps.append((round(x, 1), round(h, 2), round(z, 1)))
            z += 4.0 * every
        x += 4.0 * every
    n = sum(dy.values())
    rep = {'stage': stage.name, 'tiles': tiles, 'nav_land_tris_sampled': len(land[::every]), 'no_walkable_collider': none,
           'dy_le_0.1m': dy[0], 'dy_le_0.3m': sum(dy[k] for k in range(3)), 'dy_gt_0.5m': len(worst),
           'share_within_0.3m': round(sum(dy[k] for k in range(3)) / max(n, 1), 3),
           'collider_grid_points': grid, 'collider_points_without_navmesh': len(gaps),
           'worst': sorted(worst, reverse=True)[:15], 'gaps_sample': gaps[:: max(1, len(gaps) // 15)][:15]}
    OUT.write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k not in ('worst', 'gaps_sample')}))
    return rep


if __name__ == '__main__':
    a = sys.argv[1:]
    every = int(a[a.index('--every') + 1]) if '--every' in a else 1
    st = Path(a[0]) if a and not a[0].startswith('--') else U.PRIVATE / 'xa-nav-poco-01'
    main(st, every)
