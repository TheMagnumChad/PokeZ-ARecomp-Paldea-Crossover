"""XU: classify the placed characters for which XU_npc_heights4 found no walkable surface near the authored SV height.
Verdicts (first that applies):
  fixture      W6C fixture copy at the out-of-Paldea battle spot (-288, 1.6, -670): expected
  no colliders no collider block of the index covers x,z (tile not built / outside the converted world)
  water        nearest surface below is >0.5 m down and the authored y is within 0.6 m of the sea surface (27.1)
  high         surfaces exist but all >2 m below the authored y (SV authored off the ground: flying / on a model
               that has no collider); 'roof' when only steep (non-walkable) surfaces are near
  steep only   a surface within the window exists but none walkable (slope >= 45 deg: on a rock/cliff/prop edge)
  fault        anything else (collider missing under a walkable spot)
    XU_nosurface.py  -> D:/Games/Paldea/temp/xu/heights4-nosurface.tsv + counts
"""
import json, sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XU_npc_heights4 as N4  # noqa: E402

OUT = Path('D:/Games/Paldea/temp/xu/heights4-nosurface.tsv')


def verdict(r):
    x, y, z = r['xyz']
    sv = r['sv_y']
    if abs(x + 288) < 20 and abs(z + 670) < 20 and abs(y - 1.6) < 0.5:
        return 'fixture', None, None
    N4.hits(x, z, -1e9, -1e9)                                   # loads the index
    keys, lo, hi = N4._IDX
    if not ((lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 2] <= z) & (hi[:, 2] >= z)).any():
        return 'no colliders', None, None
    hs = N4.hits(x, z, sv - 10, sv + 5)
    below = [h for h, ny in hs if h <= sv + 0.5]
    near = max(below, default=None)
    walk_near = [h for h, ny in hs if ny >= N4.COS_WALK and sv - 2 <= h <= sv + 0.5]
    steep_near = [h for h, ny in hs if ny < N4.COS_WALK and sv - 2 <= h <= sv + 0.5]
    if near is not None and sv - near > 0.5 and abs(sv - 27.1) < 0.6:
        return 'water', near, None
    if near is None or sv - near > 2:
        return ('roof' if steep_near else 'high'), near, None
    if steep_near and not walk_near:
        return 'steep only', near, max(steep_near)
    return 'fault', near, None


if __name__ == '__main__':
    res = json.loads(N4.OUT.read_text())
    rows = []
    for r in res:
        if r['new_y'] is not None:
            continue
        v, near, steep = verdict(r)
        rows.append((r['layer'].split('@')[0], r['kind'], r['name'], *[round(c, 2) for c in r['xyz']], round(r['sv_y'], 2),
                     '' if near is None else round(near, 2), '' if steep is None else round(steep, 2), v))
    OUT.write_text('layer\tkind\tname\tx\ty\tz\tsv_y\tnearest_below\tsteep_surface\tverdict\n' +
                   '\n'.join('\t'.join(map(str, r)) for r in rows) + '\n')
    print(len(rows), dict(Counter(r[-1] for r in rows)))
    for r in rows:
        if r[-1] == 'fault':
            print('FAULT', r)
