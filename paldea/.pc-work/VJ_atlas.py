"""VJ: atlas helpers for the 881 re-unwrap (static; numpy only).

rasterize(uv, tri, res)      -> per-texel triangle id (-1 = gutter) and barycentrics for the new UV layout
sample(img, uv)              -> bilinear sample of an (H,W,C) float image at toolkit UVs (x = u*W, y = v*H)
dilate(img, mask, steps)     -> push-pull gutter fill so mips and bilinear filtering never pull in black
"""
import numpy as np


def rasterize(uv, tri, res, eps=1e-6):
    """Rasterize triangles at texel centres. Texels whose centre lies outside every triangle but within
    half a texel of one are also claimed (conservative edge), so chart borders have no holes."""
    H = W = res
    tid = np.full((H, W), -1, np.int32)
    bary = np.zeros((H, W, 3), np.float32)
    best = np.full((H, W), -np.inf, np.float32)          # min barycentric of the current owner (inside > 0)
    p = uv * res - 0.5                                    # texel-centre coordinates
    for t, (a, b, c) in enumerate(tri):
        A, B, C = p[a], p[b], p[c]
        x0 = int(np.floor(min(A[0], B[0], C[0]) - 1)); x1 = int(np.ceil(max(A[0], B[0], C[0]) + 1))
        y0 = int(np.floor(min(A[1], B[1], C[1]) - 1)); y1 = int(np.ceil(max(A[1], B[1], C[1]) + 1))
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, W - 1), min(y1, H - 1)
        if x1 < x0 or y1 < y0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        v0 = B - A; v1 = C - A
        den = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(den) < 1e-12:
            continue
        px = xs - A[0]; py = ys - A[1]
        l1 = (px * v1[1] - v1[0] * py) / den
        l2 = (v0[0] * py - px * v0[1]) / den
        l0 = 1 - l1 - l2
        m = np.minimum(np.minimum(l0, l1), l2)
        # edge tolerance: half a texel measured in barycentric units of this triangle
        tol = 0.5 / max(np.linalg.norm(v0), np.linalg.norm(v1), np.linalg.norm(C - B), 1e-6)
        sel = (m > -tol) & (m > best[y0:y1 + 1, x0:x1 + 1])
        if not sel.any():
            continue
        yy, xx = ys[sel], xs[sel]
        tid[yy, xx] = t
        best[yy, xx] = m[sel]
        bb = np.stack([l0[sel], l1[sel], l2[sel]], 1)
        bb = np.clip(bb, 0, None)
        bary[yy, xx] = bb / bb.sum(1, keepdims=True)
    return tid, bary


def interp(attr, tri, tid, bary):
    """Interpolate a per-vertex attribute (n,k) to the covered texels -> (H,W,k), zeros in gutters."""
    out = np.zeros(tid.shape + (attr.shape[1],), np.float32)
    m = tid >= 0
    t = tri[tid[m]]
    b = bary[m]
    out[m] = (attr[t[:, 0]] * b[:, 0:1] + attr[t[:, 1]] * b[:, 1:2] + attr[t[:, 2]] * b[:, 2:3])
    return out


def sample(img, uv):
    """Bilinear, wrapping. img (H,W,C) float, uv (...,2) toolkit orientation."""
    H, W = img.shape[:2]
    x = np.mod(uv[..., 0], 1.0) * W - 0.5
    y = np.mod(uv[..., 1], 1.0) * H - 0.5
    x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64)
    fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    x0 %= W; y0 %= H
    x1 = (x0 + 1) % W; y1 = (y0 + 1) % H
    return ((img[y0, x0] * (1 - fx) + img[y0, x1] * fx) * (1 - fy) +
            (img[y1, x0] * (1 - fx) + img[y1, x1] * fx) * fy)


def dilate(img, mask, steps=None):
    """Fill texels outside `mask` with the average of filled neighbours, ring by ring (no black in gutters),
    then any remainder with a push-pull pyramid average."""
    img = img.astype(np.float32).copy()
    m = mask.astype(bool).copy()
    H, W = m.shape
    n = 0
    while not m.all() and (steps is None or n < steps):
        acc = np.zeros_like(img)
        cnt = np.zeros((H, W), np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            sm = np.roll(np.roll(m, dy, 0), dx, 1)
            si = np.roll(np.roll(img, dy, 0), dx, 1)
            acc += si * sm[..., None]
            cnt += sm
        new = (~m) & (cnt > 0)
        if not new.any():
            break
        img[new] = acc[new] / cnt[new][:, None]
        m |= new
        n += 1
    if not m.all():
        img[~m] = img[m].mean(0)
    return img
