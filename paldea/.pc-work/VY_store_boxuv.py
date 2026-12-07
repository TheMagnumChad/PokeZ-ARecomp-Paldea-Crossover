"""VY: vy85-ground-store-tile-02 = vy85 (store ground, vy54 merge) + vy23's box-UV rule on steep triangles.
Why (85c2n4 frame 15700: bright green smears on the slopes behind the court, absent in 85c2a): store ground and vy32's
ground have identical vertex positions on 04_01 (0 of 266,121 differ), identical material rows (p1_tl_00_35 grass/rock,
GroundVertexBlend3MT) and similar steep weights (vy32 has MORE grass-weighted steep triangles). The one difference is UV:
the store keeps the top-down projection (UV = world x,z / BASE_SCALE) on near-vertical faces, so one texel row of the
grass layer smears down the slope; vy32 (vy23 rule) side-projects triangles with |normal.y| < 0.6.
Here: steep triangles get u = z (face along x) or x (face along z), v = -height, all / BASE_SCALE (top UVs give the
x/z values back exactly: x = u*S, z = v*S in the tile's own frame), tangent = +u projected on the vertex normal, w -1
(VY_ground_boxuv). Their vertices are duplicated per projection; meshes are re-split at 65,535 vertices.
Usage: VY_store_boxuv.py OUT_DIR
"""
import hashlib, json, os, sys
from pathlib import Path

import numpy as np

import W4_ground_blend as G

SRC = Path('D:/Games/Paldea/pc-agent-20261114/private/vy85-ground-store-tile')
STEEP = 0.6
TU = {1: np.array([0.0, 0.0, 1.0]), 2: np.array([1.0, 0.0, 0.0])}


def mesh_parts(v, idx):
    p = v[:, :12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
    nrm = v[:, 12:20].copy().view('<f2').reshape(-1, 4)[:, :3].astype(np.float64)
    uv = v[:, 28:36].copy().view('<f4').reshape(-1, 2).astype(np.float64)
    t = idx.reshape(-1, 3)
    fn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    cls = np.where(np.abs(fn[:, 1]) >= STEEP, 0, np.where(np.abs(fn[:, 0]) >= np.abs(fn[:, 2]), 1, 2))
    key = (t * 3 + cls[:, None]).ravel()                     # (vertex, projection) -> one output vertex
    ukey, inv = np.unique(key, return_inverse=True)
    src, c = ukey // 3, ukey % 3
    out = v[src].copy()
    S = G.BASE_SCALE
    for k in (1, 2):
        m = c == k
        if not m.any():
            continue
        top = uv[src[m]]                                     # (x, z) / S in the tile frame
        nuv = np.stack([top[:, 1] if k == 1 else top[:, 0], -p[src[m], 1] / S], -1).astype('<f4')
        out[m, 28:36] = nuv.view(np.uint8).reshape(-1, 8)
        nu = nrm[src[m]]; tu = TU[k][None, :] - nu * (nu @ TU[k])[:, None]
        tu /= np.maximum(np.linalg.norm(tu, axis=1, keepdims=True), 1e-9)
        tan = np.concatenate([tu, -np.ones((len(tu), 1))], 1).astype('<f2')
        out[m, 20:28] = tan.view(np.uint8).reshape(-1, 8)
    tris = inv.reshape(-1, 3)
    chunks, cur, used = [], [], set()                        # re-split at 65,535 vertices
    for tri in tris:
        new = set(tri.tolist()) - used
        if len(used) + len(new) > 65535:
            chunks.append(cur); cur, used = [], set()
            new = set(tri.tolist())
        cur.append(tri); used |= new
    chunks.append(cur)
    res = []
    for ch in chunks:
        ch = np.array(ch); u, ii = np.unique(ch.ravel(), return_inverse=True)
        res.append((out[u], ii.astype('<u2')));
    return res, int((cls > 0).sum())


def main(out):
    out = Path(out); assert not out.exists(), out
    rows, steep = {}, 0
    for f in sorted((SRC / 'romfs').rglob('*')):
        if not f.is_file():
            continue
        rel = f.relative_to(SRC / 'romfs').as_posix(); d = out / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True)
        if not rel.endswith('.trmsh'):
            if not (rel.endswith('.trmbf') and f.with_suffix('.trmsh').exists()):
                os.link(f, d)
            continue
        m = G.fb_read(f.read_bytes(), 'trmsh')
        if not m['Meshes']:
            os.link(f, d); os.link(f.with_suffix('.trmbf'), d.with_suffix('.trmbf')); continue
        bf = G.fb_read(f.with_suffix('.trmbf').read_bytes(), 'trmbf')
        meshes, bufs = [], []
        for me, buf in zip(m['Meshes'], bf['TRMeshBuffers']):
            assert len(me['meshParts']) == 1 and me['vertexDeclaration'][0]['vertexElementSizes'][0]['elementSize'] == 52
            v = np.frombuffer(bytes(buf['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, 52)
            idx = np.frombuffer(bytes(buf['IndexBuffer'][0]['Bytes']), '<u2').astype(np.int64)
            parts, n = mesh_parts(v, idx); steep += n
            for j, (vv, ii) in enumerate(parts):
                mm = json.loads(json.dumps(me)); mm['Name'] = f"{me['Name']}_b{j}"
                mm['meshParts'][0]['indexCount'] = int(len(ii))
                meshes.append(mm)
                bufs.append({'IndexBuffer': [{'Bytes': list(ii.tobytes())}], 'VertexBuffer': [{'Bytes': list(vv.tobytes())}], 'MorphTargets': []})
        d.write_bytes(G.fb_write(dict(m, Meshes=meshes), 'trmsh'))
        d.with_suffix('.trmbf').write_bytes(G.fb_write(dict(bf, TRMeshBuffers=bufs), 'trmbf'))
    for p in sorted((out / 'romfs').rglob('*')):
        if p.is_file():
            bb = p.read_bytes(); rows[p.relative_to(out / 'romfs').as_posix()] = {'sha256': hashlib.sha256(bb).hexdigest(), 'bytes': len(bb)}
    rep = {'base_layer': SRC.name, 'steep_triangles_side_projected': steep}
    (out / f'{out.name}.json').write_text(json.dumps({'src': 'VY_store_boxuv.py (vy85 + vy23 box-UV on steep faces)', 'report': rep, 'files': rows}, indent=1))
    print(rep)


if __name__ == '__main__':
    main(sys.argv[1])
