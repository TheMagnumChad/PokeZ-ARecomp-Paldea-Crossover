"""XA: navmesh coverage of each town's walkable area (static, read-only).

Footprint = the xz boxes of the town's own collider blocks (XU col-index-v2: p1n<code><band>_terrain; Mesagoza city
also p1_y*). Grid every STEP m inside any box: walkable = XU_ground.surfaces() has a surface with normal_y >= 0.707
that is not the sea plane; the TOP walkable surface is tested against the whole-Paldea navmesh (XA_spawn_nav.covered:
a face within 1.5 m in xz and 2 m in height).
  XA_town_nav.py [STEP]   -> D:/Games/Paldea/temp/xa/town-nav.json
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True


def main():
    step = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0
    import XU_ground as G
    import XA_spawn_nav as S
    idx = json.loads(Path('D:/Games/Paldea/temp/xu/col-index-v2.json').read_text())
    boxes = defaultdict(list)
    for k, b in idx.items():
        d = k.split('/')[-2]
        if d.startswith('p1n'):
            boxes[d[3:6]].append(b)
        elif d.startswith('p1_y'):
            boxes['c01'].append(b)
    polys, U = S.faces()
    covered = S.covered_fn(polys, U)
    rep = {}
    for code, bs in sorted(boxes.items()):
        seen, walk, cov = set(), 0, 0
        for b in bs:
            x = b[0]
            while x <= b[3]:
                z = b[2]
                while z <= b[5]:
                    key = (round(x / step), round(z / step))
                    if key not in seen:
                        seen.add(key)
                        px, pz = key[0] * step, key[1] * step
                        hs = [h for h, ny in G.surfaces(px, pz, b[1] - 5, b[4] + 5) if ny >= 0.707 and abs(h - 27.0) > 0.02]
                        if hs:
                            walk += 1
                            cov += covered(px, max(hs), pz)
                    z += step
                x += step
        rep[code] = {'walkable_cells': walk, 'covered': cov, 'percent': round(100 * cov / max(1, walk), 1),
                     'cell_m': step}
        print(code, rep[code], flush=True)
    Path('D:/Games/Paldea/temp/xa/town-nav.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
