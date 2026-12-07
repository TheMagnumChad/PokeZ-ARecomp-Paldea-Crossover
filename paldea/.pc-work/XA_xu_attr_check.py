"""XA: did XU's refined terrain colliders keep SV's ground attributes? (static, read-only)

For each layer (xu-terrain-col-02/03/04) and each attribute it uses: 20 primitives sampled evenly; the attribute is
compared with what SV's own .trhf collision map says at the primitive centroid (resolved to the Z-A row the same
way XA_col_attr2 does). Also lists SV materials present on the tiles that no refined block carries.

  XA_xu_attr_check.py [--layers xu-terrain-col-02 ...] [--per 20]
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--layers', nargs='*', default=['xu-terrain-col-02', 'xu-terrain-col-03', 'xu-terrain-col-04'])
    ap.add_argument('--per', type=int, default=20)
    ap.add_argument('--every', type=int, default=10, help='read every Nth collider file (sampling)')
    a = ap.parse_args(argv)
    import UI_navmesh as U
    import XA_col_attr as A
    import XA_col_attr2 as X
    rows, by_key, layer = A.za_tables()
    out = {}
    for lay in a.layers:
        prims = defaultdict(list)                  # attr -> [(file, i, centroid, tile)]
        tiles = set()
        for f in sorted((PRIV / lay / 'romfs/field_graphic/paldea_scene').glob('p1_*_terrain/*.trcol'))[::a.every]:
            b = f.read_bytes()
            tile = f'{f.parent.name[3:5]}_{f.parent.name[5:7]}'
            tiles.add(tile)
            try:
                tg = U.H.Tagfile(b)
                desc, = X._items_of(tg, 'hknpMaterialDescriptor')
                names = [d['name'] for d in tg.decode_item(desc, depth=1)]
                ti, = X._items_of(tg, 'hknpMeshShape::ShapeTagTableEntry')
                runs = [(e['meshPrimitiveKey'], e['shapeTag']) for e in tg.decode_item(ti, depth=1)]
                cents = X.prim_centroids(b)
            except Exception as e:                 # not a single-section hknp mesh block
                prims['(unreadable)'].append((f.name, 0, None, tile))
                continue
            for i, c in enumerate(cents):
                tag = [t for k, t in runs if k <= 2 * i][-1]
                prims[names[tag] if tag < len(names) else f'(tag {tag})'].append((f.name, i, c, tile))
        cache, res, sv_seen = {}, {}, Counter()
        for tile in tiles:
            nm, grid = cache.setdefault(tile, A.trhf_map(tile))
            for k in set(grid):
                sv_seen[X.full_name(nm[k], rows, by_key, layer)] += grid.count(k)

        def sv_at(c, tile):
            nm, grid = cache[tile]
            xx, yy = int(tile[:2]), int(tile[3:])
            col, row = int((c[0] - xx * 500) * 256 / 500), int((c[2] + (yy + 1) * 500) * 256 / 500)
            if not (0 <= col < 256 and 0 <= row < 256):
                return None
            return X.full_name(nm[grid[row * 256 + col]], rows, by_key, layer)
        for attr, lst in sorted(prims.items(), key=lambda kv: -len(kv[1])):
            step = max(1, len(lst) // a.per)
            sample = lst[::step][:a.per]
            agree = Counter()
            for _, _, c, tile in sample:
                sv = sv_at(c, tile) if c else None
                agree['agree' if sv == attr else f'SV says {sv}'] += 1
            res[attr] = {'primitives': len(lst), 'sampled': len(sample), 'result': dict(agree)}
        missing = {k: v for k, v in sv_seen.items() if k not in prims}
        out[lay] = {'tiles': sorted(tiles), 'by_attr': res, 'sv_classes_missing_from_layer_cells': missing}
    Path('D:/Games/Paldea/temp/xa/xu-attr-check.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for lay, v in out.items():
        print(lay, v['tiles'], 'missing', v['sv_classes_missing_from_layer_cells'])
        for attr, r in v['by_attr'].items():
            print('  ', attr, r['primitives'], r['result'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
