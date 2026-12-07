"""XU: standing height on the mounted colliders (court, paving, bridge, stairs, floor) - shared helper.
API doc: .pc-work/XU_ground_api.md. Used by the generator patches (.pc-work/XU_patches/*.patch).

    snap(x, z, y, tol=0.5) -> (y', status)
        y' = the WALKABLE collider surface (normal.y >= cos 45 deg) nearest the authored height y, searched from 2 m
        below to tol above y (then to 1.5 m above: SV spawn points can sit under their own ground). Roofs, awnings and
        props higher up are never picked. status 'collider' | 'no collider' (y kept: the fix is a collider) |
        'no index' (y kept).
    surfaces(x, z, lo_y, hi_y) -> [(height, normal_y)] every collider surface there
Index: D:/Games/Paldea/temp/xu/col-index-v2.json (XU_npc_heights4.py index) when present, else v1 (col-index.json).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
INDEX = Path('D:/Games/Paldea/temp/xu/col-index-v2.json')
V1 = Path('D:/Games/Paldea/temp/xu/col-index.json')


def _n4():
    import XU_npc_heights4 as N4
    if not INDEX.exists() and V1.exists():
        N4.INDEX2 = V1
    return N4


def surfaces(x, z, lo_y, hi_y):
    return _n4().hits(x, z, lo_y, hi_y)


def snap(x, z, y, tol=0.5):
    if not INDEX.exists() and not V1.exists():
        return y, 'no index'
    N4 = _n4()
    walk = [h for h, ny in N4.hits(x, z, y - 2.0, y + 1.5) if ny >= N4.COS_WALK]
    near = [h for h in walk if h <= y + tol] or walk
    if not near:
        return y, 'no collider'
    return round(float(min(near, key=lambda h: abs(h - y))), 3), 'collider'


if __name__ == '__main__':
    # self-check: Nemona's court spawn authored at SV's 27.585 lands on the court paint/collider 27.490, not the sand
    y, st = snap(2519.6, -729.3, 27.585)
    assert st == 'collider' and abs(y - 27.49) < 0.005, (y, st)
    print('ok', y, st)
