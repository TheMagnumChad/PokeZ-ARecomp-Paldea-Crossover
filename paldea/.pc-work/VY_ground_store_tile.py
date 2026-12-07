"""VY: vy85-ground-store-tile = vy54's per-tile merge (VY_material_slim2.tile_mesh: one mesh per layer pair in the
tile's first sub-mesh model, the other 15 empty) applied to the STORE ground (violet-station-assets: the W4 ground
90h5 drew: soft edges, tan sand) instead of vy49/vy32's rebuilt ground. The store has one .trmtr per sub-mesh; same-name
rows are identical across a tile's sub-meshes (checked 04_02, 04_03), so the tile file = their union (asserted).
Usage: VY_ground_store_tile.py OUT_DIR [tiles, default the court ring 03..05 x 01..03]
"""
import hashlib, json, sys
from pathlib import Path

import W4_ground_blend as G
import VY_material_slim2 as M

STORE = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')
M.VY49 = STORE
RING = [f'{i:02}_{j:02}' for i in (3, 4, 5) for j in (1, 2, 3)]


def main(out, tiles):
    from W4_area_visible import folder
    out = Path(out); assert not out.exists(), out
    files, rep = {}, {}
    for t in tiles:
        dirs = [folder(t, k).name for k in range(16)]
        if not (STORE / 'field_graphic/p1' / dirs[0] / 'a_sch_studio01.trmsh').exists():
            continue
        f, r = M.tile_mesh(t); files.update(f); rep[t] = r
        mats, rows, top = [], {}, None
        for d in dirs:
            p = STORE / 'field_graphic/p1' / d / 'a_sch_studio01.trmtr'
            if p.exists():
                tr = G.fb_read(p.read_bytes(), 'trmtr'); top = top or tr
                for m in tr['Materials']:
                    j = json.dumps(m, sort_keys=True)
                    assert rows.setdefault(m['Name'], j) == j, (t, m['Name'])
                    if len(rows) > len(mats):
                        mats.append(m)
        files[f'field_graphic/p1/{dirs[0]}/a_sch_studio01.trmtr'] = G.fb_write(dict(top, Materials=mats), 'trmtr')
    rows = {}
    for rel, b in files.items():
        p = out / 'romfs' / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
        rows[rel] = {'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}
    (out / f'{out.name}.json').write_text(json.dumps({'src': 'VY_ground_store_tile.py (vy54 merge on the store ground)', 'report': rep, 'files': rows}, indent=1))
    print({t: (r['draws_before'], r['draws_after']) for t, r in rep.items()})


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2].split(',') if len(sys.argv) > 2 else RING)
