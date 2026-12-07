"""Project the fitted Violet high-sock cloth onto Z-A's native knee-sock UVs."""

import json
from pathlib import Path
import sys

from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W10C_preview as preview
from W10C_project import model_parts, rasterise


def cloth_parts(model):
    return [s for s in model.submeshes if s.material == 'legs']


def main(root, source, native, texture):
    root = Path(root)
    donor = model_parts(str(root / 'sv'), source, 'normal')
    original = preview.bake(donor.materials['legs'])[..., :3]
    verts, faces, uv_tris, base = [], [], [], 0
    for sm in cloth_parts(donor):
        pos = sm.attrs['POSITION'][:, :3]
        idx = np.asarray(sm.indices).reshape(-1, 3)
        verts.append(pos)
        faces.append(idx + base)
        uv_tris.append(sm.attrs['TEXCOORD_0'][idx])
        base += len(pos)
    vx, fx, uvx = map(np.concatenate, (verts, faces, uv_tris))
    tree = BVHTree.FromPolygons([Vector(v) for v in vx], fx.tolist(), all_triangles=True)
    target = model_parts(str(root / 'za'), native, 'normal')
    bntx = (root / 'za' / texture).read_bytes()
    arr, _ = preview.T.decode(bntx)
    h, w = arr.shape[:2]
    if h != w:
        raise ValueError('Expected square knee-sock atlas')
    dist = np.full((h, w), np.inf, np.float32)
    rgb = np.zeros((h, w, 3), np.float32)
    for sm in cloth_parts(target):
        pos, nrm, mask = rasterise(sm.attrs['POSITION'][:, :3], sm.attrs['NORMAL'][:, :3],
                                   sm.attrs['TEXCOORD_0'], np.asarray(sm.indices).reshape(-1, 3), w)
        for y, x in zip(*np.nonzero(mask)):
            found, _, face, d = tree.find_nearest(Vector(pos[y, x]))
            if found is None or d >= dist[y, x]:
                continue
            v, b, c = vx[fx[face]]
            a = np.column_stack((b - v, c - v))
            u, t = np.linalg.lstsq(a, np.asarray(found) - v, rcond=None)[0]
            uv = (1 - u - t) * uvx[face, 0] + u * uvx[face, 1] + t * uvx[face, 2]
            iy, ix = np.minimum(np.maximum((uv[::-1] * original.shape[:2]).astype(int), 0),
                                np.asarray(original.shape[:2]) - 1)
            rgb[y, x], dist[y, x] = original[iy, ix], d
    cover = np.isfinite(dist)
    if not cover.any():
        raise ValueError('No target cloth texels')
    # Extend the sampled cloth colour into UV padding for compressed mip edges.
    rgb[~cover] = np.median(rgb[cover], axis=0)
    srgb = np.where(rgb <= .0031308, 12.92 * rgb, 1.055 * np.maximum(rgb, 0.) ** (1. / 2.4) - .055)
    arr[:, :, :3] = np.clip(srgb * 255. + .5, 0, 255).astype(np.uint8)
    (root / 'projection.bntx').write_bytes(preview.T.encode_into(arr, bntx))
    summary = {'texels': int(cover.sum()), 'native_projection_median_m': float(np.median(dist[cover])),
               'native_projection_p95_m': float(np.percentile(dist[cover], 95))}
    (root / 'masks.json').write_text(json.dumps(summary))


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:])
