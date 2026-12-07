"""VY: SV holes in the rebuilt DLC ground (vy39-dlc1-holes, vy40-dlc2-holes). Unmounted. W4D2 is not edited.

W4D2_dlc_parity.hole_tile (W4C rules + the DLC cover rule) is called per tile with its output dir redirected here
(W4V_layers.layer_dir patched in this process): it cuts the W4D stage's terrain COLLIDERS (placeholders + exact
non-holed blocks; it raises if a staged collider is not the regenerated chunk = the byte-mismatch check) and adds the
world-end shell when the base lacks it. Its visible-ground splice targets the W4D stage's own meshes (W4_ground_blend
triangle order), which vy34/vy35 replace, so those outputs are discarded and the SAME hole mask (effective holes,
HOLE_MIN corners) is cut into the vy34/vy35 meshes here, in VY_ground_boxuv's triangle order: holed triangles become
degenerate (a,a,a) in place; every rebuilt .trmbf is first regenerated and compared byte-for-byte with the vy34/35 file.
Usage: VY_dlc_holes.py p1_dlc1|p1_dlc2 OUT_DIR
"""
import hashlib, json, shutil, sys
from pathlib import Path

import numpy as np

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
TERRAIN = {'p1_dlc1': P / 'vy34-dlc1-terrain', 'p1_dlc2': P / 'vy35-dlc2-terrain'}


def my_cut(area, tile, hole, rep):
    """Cut `hole` (vertex grid, (n+1)^2 bool) into the vy34/35 sub-meshes of `tile`. Returns {rel: bytes}, stats."""
    import VY_terrain_dlc as T
    T.setup(area)
    import W4_ground_blend as G
    import VY_blend_wide as Wd
    import VY_ground_boxuv as B
    import W4C_ground_models as C
    from W4_area_import import tile_origin, HEIGHT_SCALE, TILE_TEXELS, TILE_WORLD
    from W4_area_visible import folder
    plan = Wd.tile_plan(tile, 1.5, {int(k): v for k, v in rep['merges'].items()})
    origin = tile_origin(tile, plan['info']['row_bounds_x'], plan['info'].get('bounds_z'))
    side_t, size, cells = plan['side'], plan['info']['width'], 128
    side = cells + 1
    texel = TILE_WORLD / TILE_TEXELS
    h = np.frombuffer(plan['words'], '<u2').reshape(size, size).astype(np.float64) * float(HEIGHT_SCALE)
    out, st = {}, {'sub_meshes_cut': 0, 'triangles_degenerate': 0, 'byte_mismatch': 0}
    for k in range(16):
        si, sj = k % 4, k // 4
        c0, r0 = si * cells, sj * cells
        hs = hole[r0:r0 + side, c0:c0 + side].ravel()
        if not hs.any():
            continue
        # VY_ground_boxuv.sub_files' triangle order (same formulas)
        cc, rr = np.meshgrid(np.arange(side), np.arange(side))
        wx, wz = float(origin[0]) + (c0 + cc) * texel, float(origin[1]) + (r0 + rr) * texel
        hsub = h[r0:r0 + side, c0:c0 + side]
        p = np.stack([wx - wx[0, 0], hsub - hsub[0, 0], wz - wz[0, 0]], -1).reshape(-1, 3).astype(np.float32).astype(np.float64)
        a = (np.arange(cells)[:, None] * side + np.arange(cells)[None, :]).ravel()
        lt = np.concatenate([np.stack([a, a + side, a + side + 1], 1), np.stack([a, a + side + 1, a + 1], 1)])
        ta = (r0 + a // side) * plan['n'] + (c0 + a % side)
        tidx = np.concatenate([ta, ta + plan['n'] * plan['n']])
        fn = np.cross(p[lt[:, 1]] - p[lt[:, 0]], p[lt[:, 2]] - p[lt[:, 0]])
        fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
        cls = np.where(np.abs(fn[:, 1]) >= B.STEEP, 0, np.where(np.abs(fn[:, 0]) >= np.abs(fn[:, 2]), 1, 2))
        key = plan['key'][tidx] * 3 + cls
        order = np.argsort(key, kind='stable')
        seq = np.concatenate([lt[order[key[order] == u]] for u in np.unique(key)])
        drop = C.holed(hs[seq])
        if not drop.any():
            continue
        _, fs = B.sub_files(plan, origin, si, sj)
        rel = f'{folder(tile, k)}/{G.MODEL}.trmbf'.replace(chr(92), '/')
        mine = (TERRAIN[area] / 'romfs' / rel).read_bytes()
        if fs[f'{G.MODEL}.trmbf'] != mine:
            st['byte_mismatch'] += 1; continue
        buf = G.fb_read(mine, 'trmbf')['TRMeshBuffers'][0]
        index = bytes(buf['IndexBuffer'][0]['Bytes'])
        assert len(index) == 6 * len(seq)
        out[rel] = C.splice(mine, index, C.degenerate(index, drop))
        st['sub_meshes_cut'] += 1; st['triangles_degenerate'] += int(drop.sum())
    return out, st


def run(area, root):
    import W4D2_dlc_parity as W
    import W4V_layers as L
    import W4D_dlc_world as D
    rep = json.loads((TERRAIN[area] / 'vy-dlc-report.json').read_text())['tiles']
    tmp = root / '_w4c'
    L.layer_dir = lambda a, layer: tmp / layer
    rows, files = {}, {}
    for tile in D.tiles(area):
        try:
            fs, st = W.hole_tile(area, tile, write=True)
        except ValueError as e:                               # staged collider != regenerated chunk, etc.
            rows[tile] = {'error': str(e)[:200]}; print(tile, 'ERROR', str(e)[:120], flush=True); continue
        import W4C_ground_models as C
        hole, _ = C.read_holes(tile)
        if hole.any() and C._tile_terrain(tile):
            hole, _ = C.effective_holes(tile, hole)
        cut, mst = my_cut(area, tile, hole, rep[tile]) if hole.any() else ({}, {'sub_meshes_cut': 0, 'triangles_degenerate': 0, 'byte_mismatch': 0})
        for rel, body in cut.items():
            d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
            files[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
        rows[tile] = {'hole_texels': st['hole_texels'], 'hole_texels_cut': st.get('hole_texels_cut', 0),
                      'components': [(c['texels'], c['lid_median'], c['model_cover'], c['cut']) for c in st.get('hole_components', [])],
                      'colliders': st.get('colliders'), 'w4c_blocks': st.get('blocks', 0), 'worldend': st['worldend'], 'ground': mst}
        print(tile, rows[tile]['hole_texels_cut'], 'texels cut,', mst, flush=True)
    # collider part files written by hole_tile (placeholders, new blocks, part scenes); W4D-ground splices dropped
    mf = 0
    for f in (tmp / 'w4c' / 'files').rglob('*') if (tmp / 'w4c' / 'files').exists() else []:
        if f.is_file() and not f.name.endswith('.trmbf'):
            rel = f.relative_to(tmp / 'w4c' / 'files').as_posix()
            d = root / 'w4c-files' / rel; d.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, d); mf += 1
    shutil.rmtree(tmp)
    (root / f'{root.name}.json').write_text(json.dumps({'src': 'VY_dlc_holes.py', 'area': area, 'files': files,
                                                       'collider_files': mf, 'tiles': rows}, indent=1))
    return rows, files, mf


if __name__ == '__main__':
    import os
    os.environ.update(W4_PLACE_COL='za', W4_ANIM_COMPANIONS='1', W4_PLACE_ONLY='(?!)',   # = W4D2.child_env(), before
                      W4_SRT_VERSION=os.environ.get('W4_SRT_VERSION', '2'), W4D2_WORLDEND='tile')  # any W4 import
    area, root = sys.argv[1], Path(sys.argv[2]); assert not root.exists(); root.mkdir(parents=True)
    rows, files, mf = run(area, root)
    err = [t for t, r in rows.items() if 'error' in r]
    mism = sum(r['ground']['byte_mismatch'] for r in rows.values() if 'ground' in r)
    print(area, 'tiles', len(rows), 'errors', err, 'ground files cut', len(files), 'collider files', mf, 'byte mismatches', mism)
