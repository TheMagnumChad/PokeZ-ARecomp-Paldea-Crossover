"""XT round 31: the Pokemon League walkable-grounds flood (was D:/Games/Paldea/temp/xt/r29_league_flood.py, round 29),
as a .pc-work step so the town chain does not depend on a per-PC file.
Flood fill on the walkable ground index (XU_ground) from three plaza seeds at y 200: 2 m cells, step <= 0.6 m,
open sky above (no collider within 3..60 m over the cell), inside the search box x 1808..2204, z -2260..-1892.
XT_city_spawns6b then keeps the hand-checked League bounds (x 1890..2060, z -2180..-2010).
Usage: XT_league_flood.py [OUT_JSON]   (default D:/Games/Paldea/temp/xt/r29-league-cells.json)
"""
import json, sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
C = 2.0
Y0 = 200.1
BOX = (1808, 2204, -2260, -1892)
SEEDS = [(1926.1, -2070.5), (1998.1, -2140.5), (1966.1, -2092.5)]
OUT = Path('D:/Games/Paldea/temp/xt/r29-league-cells.json')


def walk(X, x, z, near):
    s = [h for h, n in X.surfaces(x, z, near - 3, near + 3) if n >= 0.7 and abs(h - near) <= 0.6]
    return min(s, key=lambda h: abs(h - near)) if s else None


def flood():
    import XU_ground as X
    seen = {}
    for sx, sz in SEEDS:
        k = (round(sx / C), round(sz / C))
        h = walk(X, k[0] * C, k[1] * C, Y0)
        if h is not None:
            seen[k] = h
    q = deque(seen)
    while q:
        k = q.popleft()
        h = seen[k]
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (k[0] + d[0], k[1] + d[1])
            x, z = n[0] * C, n[1] * C
            if n in seen or not (BOX[0] <= x <= BOX[1] and BOX[2] <= z <= BOX[3]):
                continue
            hn = walk(X, x, z, h)
            if hn is None or X.surfaces(x, z, hn + 3, hn + 60):
                continue
            seen[n] = hn
            q.append(n)
    return {f'{k[0]},{k[1]}': v for k, v in seen.items()}


if __name__ == '__main__':
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    cells = flood()
    out.write_text(json.dumps(cells))
    print(out, len(cells), 'cells')
