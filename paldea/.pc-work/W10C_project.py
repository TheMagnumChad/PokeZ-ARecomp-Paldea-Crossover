"""W10C: bake the Violet garment's look into a Z-A garment's UV space by 3D closest-surface projection.

Run inside Blender (numpy + mathutils):
  blender -b --factory-startup --python W10C_project.py -- <body p1|p2> <za_root> <za_trmdl rel> <za_mesh_name> <sv_root> <sv_trmdl rel> <sv_mode> <out.npz>

For every texel of the Z-A garment's albedo the script finds the garment surface point that owns it
(UV-space rasterisation, LOD0), then the nearest point on the Violet garment (both garments sit on the
same Z-A player rest pose; the Violet one comes from the AE rig fit) and samples the Violet albedo there.
Outputs (private): projected Violet colour, Z-A texel position/normal, coverage and match distance.
"""
import os
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W10C_tex as T  # noqa: E402
import za_trinity as zt  # noqa: E402


def model_parts(root, rel, mode=None):
    zt.set_game_root(root)
    path = os.path.join(root, rel)
    mats = None
    if mode:
        for st in zt.read_trmmt(os.path.splitext(path)[0] + '.trmmt'):
            if st['name'] == mode:
                mats = st['trmtr'] or None
    return zt.Model(path, material_paths=mats)


def rasterise(pos, nrm, uv, tri, size):
    """Per-texel 3D position/normal for one mesh in its own UV space (V down, like the texture)."""
    P = np.zeros((size, size, 3), np.float32)
    N = np.zeros((size, size, 3), np.float32)
    C = np.zeros((size, size), bool)
    px = np.stack([uv[:, 0] * size, uv[:, 1] * size], 1)   # za_trinity already returns 1 - v (image rows)
    for a, b, c in tri:
        pa, pb, pc = px[a], px[b], px[c]
        x0, y0 = np.floor(np.minimum(np.minimum(pa, pb), pc)).astype(int)
        x1, y1 = np.ceil(np.maximum(np.maximum(pa, pb), pc)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, size - 1), min(y1, size - 1)
        if x1 < x0 or y1 < y0:
            continue
        ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        qx, qy = xs + 0.5, ys + 0.5
        d = (pb[1] - pc[1]) * (pa[0] - pc[0]) + (pc[0] - pb[0]) * (pa[1] - pc[1])
        if abs(d) < 1e-12:
            continue
        w0 = ((pb[1] - pc[1]) * (qx - pc[0]) + (pc[0] - pb[0]) * (qy - pc[1])) / d
        w1 = ((pc[1] - pa[1]) * (qx - pc[0]) + (pa[0] - pc[0]) * (qy - pc[1])) / d
        w2 = 1 - w0 - w1
        ins = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if not ins.any():
            continue
        w = np.stack([w0[ins], w1[ins], w2[ins]], 1)
        P[ys[ins], xs[ins]] = w @ pos[[a, b, c]]
        N[ys[ins], xs[ins]] = w @ nrm[[a, b, c]]
        C[ys[ins], xs[ins]] = True
    return P, N, C


def main(body, za_root, za_rel, za_mesh, sv_root, sv_rel, sv_mode, out):
    za = model_parts(za_root, za_rel)
    part, = [s for s in za.submeshes if s.name == za_mesh]
    mat = za.materials[part.material]
    alb = T.decode(zt.read_file(mat.texture('BaseColorMap')))[0]
    size = alb.shape[0]
    pos, nrm = part.attrs['POSITION'][:, :3], part.attrs['NORMAL'][:, :3]
    tri = np.asarray(part.indices).reshape(-1, 3)
    P, N, C = rasterise(pos, nrm, part.attrs['TEXCOORD_0'], tri, size)

    sv = model_parts(sv_root, sv_rel, sv_mode)
    verts, faces, fuv, fimg = [], [], [], []
    images, base = {}, 0
    for s in sv.submeshes:
        m = sv.materials[s.material]
        key = m.texture('BaseColorMap')
        if key not in images:
            images[key] = T.decode(zt.read_file(key))[0][..., :3].astype(np.float32)
        t = np.asarray(s.indices).reshape(-1, 3)
        verts.append(s.attrs['POSITION'][:, :3])
        faces.append(t + base)
        fuv.append(s.attrs['TEXCOORD_0'][t])
        fimg += [key] * len(t)
        base += len(s.attrs['POSITION'])
    V = np.concatenate(verts)
    F = np.concatenate(faces)
    FUV = np.concatenate(fuv)
    keys = sorted(images)
    FI = np.array([keys.index(k) for k in fimg])
    bvh = BVHTree.FromPolygons([Vector(v) for v in V], F.tolist(), all_triangles=True)

    out_rgb = np.zeros((size, size, 3), np.float32)
    dist = np.full((size, size), np.inf, np.float32)
    ys, xs = np.nonzero(C)
    for y, x in zip(ys, xs):
        hit = bvh.find_nearest(Vector(P[y, x]))
        if hit[0] is None:
            continue
        loc, _, fi, d = hit
        a, b, c = V[F[fi]]
        # barycentric of loc in triangle fi
        v0, v1, v2 = b - a, c - a, np.array(loc) - a
        d00, d01, d11 = v0 @ v0, v0 @ v1, v1 @ v1
        d20, d21 = v2 @ v0, v2 @ v1
        den = d00 * d11 - d01 * d01 or 1e-12
        w1 = (d11 * d20 - d01 * d21) / den
        w2 = (d00 * d21 - d01 * d20) / den
        uv = (1 - w1 - w2) * FUV[fi, 0] + w1 * FUV[fi, 1] + w2 * FUV[fi, 2]
        img = images[keys[FI[fi]]]
        h, w = img.shape[:2]
        ty = int(np.clip(uv[1] * h, 0, h - 1))   # same row convention as the Z-A texture
        tx = int(np.clip(uv[0] * w, 0, w - 1))
        out_rgb[y, x] = img[ty, tx]
        dist[y, x] = d
    np.savez_compressed(out, sv_rgb=out_rgb.astype(np.uint8), dist=dist, pos=P, nrm=N, cover=C, za_alb=alb)
    vis = np.concatenate([out_rgb.astype(np.uint8), np.full((size, size, 1), 255, np.uint8)], -1)
    T.png(vis, os.path.splitext(out)[0] + '_sv.png')
    print('texels', int(C.sum()), 'median dist', float(np.median(dist[C])), 'p95', float(np.percentile(dist[C], 95)))


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:][:8])
