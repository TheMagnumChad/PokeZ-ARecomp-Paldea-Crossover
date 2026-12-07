"""XU: NPC/trainer spawn heights vs the mounted collision surface (Nemona's 8.5 cm-under-the-court fault, as a rule).

For every unique spawner name in the mounted placement_npc_spawner_transform tables (current build: ek5, w6t-paldea-
trainers; release candidate: cgroup@e92751e52e = DT town NPCs + the rest) a vertical ray at the row's x,z goes through
the mounted Paldea colliders (store layers below; converted hknp blocks, verts / 512 world). Top surface = the highest
surface between y-3 m and y+1 m. dy = row y - top. Fault: dy < -3 cm (under the surface) or dy > +3 cm (floating).
The transform rows mirror the spawner scene pose (W6C_build: AttachTransformEnable false), so the report names the
spawner; a fix must also move the scene object (see XU_stance_ground2.py) - the corrected tables here are rows only.
    XU_npc_heights.py index            -> D:/Games/Paldea/temp/xu/col-index.json (bbox per collider file; ~10 min once)
    XU_npc_heights.py report           -> D:/Games/Paldea/temp/xu/npc-heights.json + counts + 20 worst
    XU_npc_heights.py build            -> private/xu-npc-heights-01 (corrected tables, unmounted); refuses overwrite
"""
import hashlib, json, struct, sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XA_col_attr as A  # noqa: E402
import XU_court_heights as H  # noqa: E402

STORE = Path('D:/Games/Paldea/shared-build/store')
COL_LAYERS = ('violet-station-assets@9e28c73ca8', 'ek5@c87b927395', 'academy-area-registry@f007e02aeb',
              'cgroup@e92751e52e', 'w6t-paldea-trainers@d7f3290cfd')       # later wins on the same path
TABLES = ('ek5@c87b927395', 'w6t-paldea-trainers@d7f3290cfd', 'cgroup@e92751e52e')
INDEX = Path('D:/Games/Paldea/temp/xu/col-index.json')
OUT = Path('D:/Games/Paldea/temp/xu/npc-heights.json')
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
NAME = 'xu-npc-heights-01'
TOL = 0.03


def outdoor(r):
    """Rows within 100 m of the origin are interior-room spaces (UM/stock rooms), not Paldea ground."""
    return abs(r['xyz'][0]) > 100 or abs(r['xyz'][2]) > 100


def rel_transform():
    import W6C_build as W
    return W.L['transform'] + '.bin', W


def index():
    files = {}
    for lay in COL_LAYERS:
        root = STORE / lay / 'romfs'
        for f in root.glob('field_graphic/**/*.trcol'):
            files[f.relative_to(root).as_posix()] = f            # later layer wins
    out = {}
    for rel, f in files.items():
        try:
            v = np.array(A.block_verts(f.read_bytes()))
        except Exception:
            continue
        lo, hi = v.min(0), v.max(0)
        out[f.as_posix()] = [round(float(x), 3) for x in (*lo, *hi)]
    INDEX.write_text(json.dumps(out))
    return out


def rows():
    rel, W = rel_transform()
    from W9_flat import Schema
    sch = Schema(W._za(W.L['transform'] + '.bfbs'))
    stock = {r['Name'] for g in sch.decode(W._za(rel))['values'] for r in g['root']}   # Z-A's own rows: other spaces
    for t in TABLES:
        v = sch.decode((STORE / t / 'romfs' / rel).read_bytes())
        seen = {}
        for g in v['values']:
            for r in g['root']:
                if r['Name'] not in stock:
                    seen.setdefault(r['Name'], (r['Position']['X'], r['Position']['Y'], r['Position']['Z']))
        yield t, seen


def report():
    idx = json.loads(INDEX.read_text())
    boxes = [(k, np.array(b)) for k, b in idx.items()]
    lo = np.array([b[:3] for _, b in boxes]); hi = np.array([b[3:] for _, b in boxes]); keys = [k for k, _ in boxes]
    cache, res = {}, []
    for table, seen in rows():
        for name, (x, y, z) in seen.items():
            m = (lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 2] <= z) & (hi[:, 2] >= z) & (lo[:, 1] <= y + 1) & (hi[:, 1] >= y - 3)
            top = None
            for i in np.nonzero(m)[0]:
                k = keys[i]
                tris = cache.get(k)
                if tris is None:
                    tris = cache[k] = H.col_tris(Path(k))
                ok = tris[((tris[..., 0].min(1) <= x) & (tris[..., 0].max(1) >= x) & (tris[..., 2].min(1) <= z) &
                           (tris[..., 2].max(1) >= z))]
                for tri in ok:
                    h = H.top([tri], x, z)
                    if h is not None and y - 3 <= h <= y + 1 and (top is None or h > top):
                        top = h
            res.append({'table': table, 'name': name, 'xyz': [round(x, 3), round(y, 3), round(z, 3)],
                        'top': None if top is None else round(top, 3),
                        'dy_cm': None if top is None else round(100 * (y - top), 1)})
    OUT.write_text(json.dumps(res, indent=0))
    return res


def summary(res):
    res = [r for r in res if outdoor(r)]
    for t in TABLES:
        rs = [r for r in res if r['table'] == t]
        c = Counter('no surface' if r['dy_cm'] is None else 'under' if r['dy_cm'] < -100 * TOL else
                    'floating' if r['dy_cm'] > 100 * TOL else 'ok' for r in rs)
        print(t.split('@')[0], len(rs), dict(c))
    bad = sorted((r for r in res if r['dy_cm'] is not None and abs(r['dy_cm']) > 100 * TOL), key=lambda r: -abs(r['dy_cm']))
    for r in bad[:20]:
        print(f"  {r['dy_cm']:+7.1f} cm  {r['table'].split('@')[0]:20s} {r['name'][:44]:44s} {r['xyz']}")


def build(res):
    rel, W = rel_transform()
    from W9_flat import Schema
    from W9_flat_write import encode
    sch = Schema(W._za(W.L['transform'] + '.bfbs'))
    fix = {}
    for r in res:
        if outdoor(r) and r['dy_cm'] is not None and abs(r['dy_cm']) > 100 * TOL:
            fix.setdefault(r['table'], {})[r['name']] = r['top']
    out = PRIV / NAME
    if out.exists():
        raise SystemExit(f'{out} exists; refusing')
    files = {}
    for t, names in fix.items():
        raw = (STORE / t / 'romfs' / rel).read_bytes()
        v = sch.decode(raw)
        for g in v['values']:
            for r in g['root']:
                if r['Name'] in names:
                    r['Position']['Y'] = struct.unpack('<f', struct.pack('<f', names[r['Name']]))[0]
        data = encode(sch, v)
        back = sch.decode(data)
        assert back == v, f'{t}: re-encoded table did not read back'
        files[f'{t}/romfs/{rel}'] = data
    for k, data in files.items():
        p = out / k
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    (out / f'{NAME}.json').write_text(json.dumps({'source': 'XU_npc_heights.py (rows only; scene poses not moved)',
        'note': 'one corrected table per source layer, under <layer>/romfs; not a mountable single romfs',
        'files': {k: {'bytes': len(v), 'sha256': hashlib.sha256(v).hexdigest()} for k, v in files.items()}}, indent=1))
    print(out.as_posix(), {t: len(n) for t, n in fix.items()})


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode == 'index':
        print(len(index()))
    elif mode == 'report':
        summary(report())
    elif mode == 'build':
        build(json.loads(OUT.read_text()))
    else:
        raise SystemExit(__doc__)
