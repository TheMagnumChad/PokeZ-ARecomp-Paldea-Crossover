"""XU: name the SV model (collider placement) under a placed character that has no Z-A collider.
For each point: every SV collision placement of its tile's streaming scenes (W4C scene_col_refs, all bands), world
triangles, vertical ray at x,z; report placements with a surface within 0.3 m of the row height and their band.
    XU_missing_models.py   -> names for w6t_037 / w6t_047 / w6t_202 (from D:/Games/Paldea/temp/xu/missing-colliders.json)"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4C_ground_models as C  # noqa: E402
from W4_area_import import tile_of  # noqa: E402

PTS = ('spawner_pld_w6t_00000037', 'spawner_pld_w6t_00000047', 'spawner_pld_w6t_00000202')


def hits(x, y, z):
    tile = tile_of(x, z)
    out = []
    for band, body in C.tile_scenes(tile, C.ALL_BANDS).items():
        refs = C.scene_col_refs(body)[0]
        tris = C.local_triangles(sorted({p for p, _ in refs}))
        for p, m in refs:
            t = tris[p][0]
            if not len(t):
                continue
            w = t.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
            w = w.reshape(-1, 3, 3)
            for h, _ in C.surfaces(x, z, w):
                if abs(h - y) <= 0.3:
                    out.append({'band': band, 'collider': p, 'surface_y': h})
    return tile, out


if __name__ == '__main__':
    rows = {r['name']: r for r in json.loads(Path('D:/Games/Paldea/temp/xu/missing-colliders.json').read_text())}
    for n in PTS:
        x, y, z = rows[n]['xyz']
        tile, h = hits(x, y, z)
        print(n, tile, [x, y, z], h[:3])
