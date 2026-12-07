"""VY: vy93-court-exact. Court paint redrawn at 4096 as geometry (lead item 4; replaces vy29-court's bicubic upscale).
SV's court_alb (1024, 6 flat colours) is made only of straight edges (axis lines, the mosaic's triangles and the
lines' diagonal segment ends) and the centred ellipses (circles on the 24 x 20 m court). Each texel's colour areas are
stairs that sample those edges. Reconstruction: for every colour k, a Gaussian-weighted least-squares PLANE
(c + a*dx + b*dy, sigma 1.2 texels) through its 0/1 area around each texel. A plane through a sampled straight edge
puts its 0.5 level on the true edge (the stairs average out); on the arcs (radius >= 40 texels) the error of a plane
over the window is ~s^2/2R < 0.03 texel. Each 4096 pixel takes the colour whose plane (bilinear over the 4 nearest
texels) is highest, anti-aliased by its distance to the boundary with the runner-up (|v1 - v2| / |grad|, one output
pixel = 0.25 texel). Colours: the art's own 6 means; layout: the art's own (nothing added). Corners are rounded by
~1 texel (2.3 cm). Same path, format and name as vy29 (BC7 sRGB, 4096, mips).
Usage: VY_court_exact.py OUT_DIR | --preview PNG
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np
from PIL import Image

import W10C_tex as T
import VY_court as C

UP, SIG, R = 4, 1.2, 4


def planes(lab, K):
    """-> c, a, b [K, H, W]: weighted plane fit of each colour's indicator around each texel."""
    o = np.arange(-R, R + 1, dtype=np.float32); g = np.exp(-o ** 2 / (2 * SIG ** 2))
    W0 = g.sum() ** 2; Wxx = (g * o ** 2).sum() * g.sum()
    H, W = lab.shape; c = np.zeros((K, H, W), np.float32); a = np.zeros_like(c); b = np.zeros_like(c)
    for k in range(K):
        I = np.pad((lab == k).astype(np.float32), R, mode='edge')
        # separable: rows then columns
        r0 = sum(g[i] * I[:, i:i + W] for i in range(2 * R + 1))            # weight along x
        rx = sum(g[i] * o[i] * I[:, i:i + W] for i in range(2 * R + 1))     # x moment
        c[k] = sum(g[j] * r0[j:j + H] for j in range(2 * R + 1)) / W0
        a[k] = sum(g[j] * rx[j:j + H] for j in range(2 * R + 1)) / Wxx
        b[k] = sum(g[j] * o[j] * r0[j:j + H] for j in range(2 * R + 1)) / Wxx
    return c, a, b


def render(art):
    pal, lab = C.palette(art.astype(np.float64)); K = len(pal); H, W = lab.shape
    c, a, b = planes(lab, K)
    out = np.empty((H * UP, W * UP, 3), np.uint8)
    xs = (np.arange(W * UP) + 0.5) / UP - 0.5
    x0 = np.clip(np.floor(xs).astype(int), 0, W - 2); fx = (xs - x0).astype(np.float32)
    for Y0 in range(0, H * UP, 256):
        ys = (np.arange(Y0, Y0 + 256) + 0.5) / UP - 0.5
        y0 = np.clip(np.floor(ys).astype(int), 0, H - 2); fy = (ys - y0).astype(np.float32)
        v = np.zeros((K, 256, W * UP), np.float32); ga = np.zeros_like(v); gb = np.zeros_like(v)
        for dy in (0, 1):
            wy = (fy if dy else 1 - fy)[:, None]; jy = (y0 + dy)[:, None]; ey = (ys[:, None] - jy).astype(np.float32)
            for dx in (0, 1):
                wx = (fx if dx else 1 - fx)[None, :]; ix = (x0 + dx)[None, :]; ex = (xs[None, :] - ix).astype(np.float32)
                w = wy * wx
                for k in range(K):
                    ck, ak, bk = c[k][jy, ix], a[k][jy, ix], b[k][jy, ix]
                    v[k] += w * (ck + ak * ex + bk * ey); ga[k] += w * ak; gb[k] += w * bk
        o = np.argsort(-v, 0); t1, t2 = o[0], o[1]
        v1 = np.take_along_axis(v, o[:1], 0)[0]; v2 = np.take_along_axis(v, o[1:2], 0)[0]
        gx = np.take_along_axis(ga, o[:1], 0)[0] - np.take_along_axis(ga, o[1:2], 0)[0]
        gy = np.take_along_axis(gb, o[:1], 0)[0] - np.take_along_axis(gb, o[1:2], 0)[0]
        dist = (v1 - v2) / np.maximum(np.hypot(gx, gy), 1e-4)                 # texels from the boundary
        t = np.clip(0.5 + dist / (1.0 / UP), 0.5, 1.0)[..., None]
        out[Y0:Y0 + 256] = np.clip(np.round(pal[t1] * t + pal[t2] * (1 - t)), 0, 255)
    return out


def build():
    body = (C.SRC / C.REL).read_bytes()
    art = np.asarray(T.decode(body)[0])[..., :3]
    big = render(art)
    rgba = np.concatenate([big, np.full(big.shape[:2] + (1,), 255, np.uint8)], -1)
    return art, rgba, T.encode_resized(rgba, body)


if __name__ == '__main__':
    if sys.argv[1] == '--preview':
        body = (C.SRC / C.REL).read_bytes(); art = np.asarray(T.decode(body)[0])[..., :3]
        new = render(art); old = C.crisp(art)[..., :3]
        rows = []
        for (y, x) in ((1880, 1440), (1180, 1500), (2360, 1250), (230, 1460)):   # circle edge, mosaic, mosaic, line ends
            rows.append(np.concatenate([np.asarray(Image.fromarray(art[y // 4:y // 4 + 64, x // 4:x // 4 + 64]).resize((256, 256), Image.NEAREST)),
                                        old[y:y + 256, x:x + 256], new[y:y + 256, x:x + 256]], 1))
        Image.fromarray(np.concatenate(rows, 0)).save(sys.argv[2]); print('preview', sys.argv[2]); sys.exit()
    root = Path(sys.argv[1]); assert not root.exists(), root
    art, rgba, out = build()
    d = root / 'romfs' / C.REL; d.parent.mkdir(parents=True); d.write_bytes(out)
    (root / f'{root.name}.json').write_text(json.dumps({'src': 'VY_court_exact.py (court paint as plane-fit geometry at 4096)', 'files': {C.REL: {
        'sha256': hashlib.sha256(out).hexdigest(), 'bytes': len(out)}}}, indent=1))
    print(root, len(out))
