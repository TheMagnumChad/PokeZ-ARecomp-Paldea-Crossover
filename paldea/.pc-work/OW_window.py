"""OW: collider window analysis for the p1_wrlv W4C variants (static, read-only; writes only a JSON under D:/Games/Paldea/temp).

  OW_window.py --report                  # new layer (s band) vs m,l,xl,xxl vs taper; writes ow-window.json
  OW_window.py --taper 17900             # greedy list of tiles whose s band must go to fit the limit

Per-tile W4C block counts of the m,l,xl,xxl (old) layer are read from the stale composed stage
(p1_wrlv.stale-20261202): one p1c<xxyy>_terrainNNNN.trcol file = one collider block.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import W4V_layers as L

AREA = 'p1_wrld'
LAYERS = ('lod', 'water', 'clod', 'detail', 'w4t', 'w4c', 'town', 'grass')
STALE = L.STAGING / 'p1_wrlv.stale-20261202'
OUT = Path(r'D:/Games/Paldea/temp/ow-window.json')


def old_counts():
    c = {}
    for f in STALE.rglob('p1c*_terrain*.trcol'):
        code = f.name[3:7]
        c[f'{code[:2]}_{code[2:]}'] = c.get(f'{code[:2]}_{code[2:]}', 0) + 1
    return c


def plans():
    out = {}
    for lay in LAYERS:
        j = L.layer_dir(AREA, lay) / 'layer.json'
        if j.exists():
            out[lay] = json.loads(j.read_bytes())['plan']
    return out


def budget(pl, w4c_counts):
    pl = dict(pl)
    pl['w4c'] = dict(pl['w4c'], colliders=w4c_counts)
    return L.window_budget(AREA, pl)


def taper(pl, new, old, limit):
    """Drop the s band (new -> old counts) tile by tile, largest s share first, until the worst window fits."""
    import W4_streamed_world as W
    reg = L.region(AREA)
    counts, dropped = dict(new), []
    while True:
        b = budget(pl, counts)
        if b['max_colliders_loaded'] <= limit:
            return counts, dropped, b
        px, pz = b['worst_position']
        near = [t for t in reg['tiles'] if counts.get(t, 0) > old.get(t, 0)
                and abs(reg['tile_box'](t)[0][0] - px) <= W.EXTENT and abs(reg['tile_box'](t)[0][1] - pz) <= W.EXTENT]
        if not near:
            return counts, dropped, b
        t = max(near, key=lambda t: counts[t] - old.get(t, 0))     # largest s share inside the worst window
        counts[t] = old.get(t, 0)
        dropped.append(t)


if __name__ == '__main__':
    a = sys.argv[1:]
    pl = plans()
    new = dict(pl['w4c']['colliders'])
    old = old_counts()
    tiles = sorted(set(new) | set(old))
    new = {t: new.get(t, 0) for t in tiles}
    old = {t: old.get(t, 0) for t in tiles}
    res = {'w4c_total': {'new_all_bands': sum(new.values()), 'm_l_xl_xxl': sum(old.values())}}
    res['window_new'] = budget(pl, new)
    res['window_m_l_xl_xxl'] = budget(pl, old)
    limit = int(a[1]) if a[:1] == ['--taper'] and len(a) > 1 else 17900
    counts, dropped, b = taper(pl, new, old, limit)
    res['taper'] = {'limit': limit, 'tiles_dropping_s': sorted(dropped), 'n': len(dropped), 'window': b,
                    's_blocks_kept': sum(counts.values()) - sum(old.values()),
                    's_blocks_total': sum(new.values()) - sum(old.values())}
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: (v if k != 'taper' else {kk: vv for kk, vv in v.items() if kk != 'tiles_dropping_s'})
                      for k, v in res.items()}, default=str)[:1800])
