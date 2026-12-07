"""VJ: rebuild the 881 Rushing Currents body textures on the new UV layout (VJ_mesh.py), SV/Z-A style.

Not a resample of the smeared albedo: the old albedo is only read to learn WHICH colour region each
surface point belongs to. Everything is then repainted from 3D-surface data, so it is seam-free and has
even resolution:
  1. palette   - k-means (Lab) over the old colours sampled at every new texel -> clean flat region colours
                 (design colours kept; brush noise snapped away). Close clusters merged.
  2. regions   - region labels denoised by surface-neighbourhood voting (3D radius, normal-aware), then
                 evaluated at 2048 with smooth, antialiased contours.
  3. markings  - small white shell spots re-made as true discs (centroid + equivalent radius on the
                 surface); thin dark ink (cracks, face marks) kept as a crisp antialiased line layer.
  4. linework  - constant-width dark seams drawn along the shell plate borders (distance-to-boundary on
                 the surface), colour = darkened local colour (SV style, no pure black).
  5. shading   - baked ambient occlusion (64-direction depth-map visibility) applied softly + a gentle
                 top-light gradient, like SV's painted albedo; AO also written as its own map.
  6. normal    - shallow grooves for plate seams and ink cracks, tangent space from the new UVs.
  7. eye       - the painted eye decal (flat, undistorted in the old layout) is re-sampled 2x with Lanczos
                 + halo-clamped sharpening; its background blends into the new flat body blue.
  8. rare      - same regions, colours taken from the old rare albedo.
Outputs PNGs into D:/Games/Paldea/temp/vj/tex/ (alb, rare_alb 2048; ao, nrm 1024) + palette report.
Run: D:/Games/Paldea/tools/vj-uv/venv/Scripts/python.exe -I VJ_tex.py [palette]
"""
import json
import sys
import time
from pathlib import Path

TK = r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit'
sys.path.insert(0, TK + r'\source')
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageFilter
from scipy.spatial import cKDTree
import za_formats as zf
import za_trinity as zt
import VJ_atlas as VA

OUT = Path(r'D:\Games\Paldea\temp\vj')
TEX = OUT / 'tex'
CACHE = OUT / 'cache'
SRC = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\mods\w12-sv-pokemon\romfs\ik_pokemon\data\pm0881\pm0881_00_00')
RES = 2048
WRK = 1024
K = 16


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def bntx(name):
    img = zf.Bntx((SRC / ('pm0881_00_00_%s.bntx' % name)).read_bytes()).textures[0].decode(0, 0, apply_comp_sel=False)
    img = img if hasattr(img, 'convert') else Image.fromarray(img)
    return np.asarray(img.convert('RGBA'), np.float32) / 255.0


# ---------------------------------------------------------------- colour space
def srgb_to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def to_lab(rgb):
    l = srgb_to_lin(np.clip(rgb, 0, 1))
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = l @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


# ---------------------------------------------------------------- texel data
class Texels:
    """Covered texels of the new atlas at one resolution: index, triangle, 3D position, normal, old uv."""

    def __init__(self, res, mesh, N):
        f = CACHE / ('atlas%d.npz' % res)
        if f.is_file():
            d = np.load(f)
            tid, bary = d['tid'], d['bary']
        else:
            tid, bary = VA.rasterize(mesh['uv'], mesh['tri'], res)
            np.savez_compressed(f, tid=tid, bary=bary)
        self.res = res
        self.tid = tid
        self.mask = tid >= 0
        self.yx = np.nonzero(self.mask)
        t = mesh['tri'][tid[self.mask]]
        b = bary[self.mask]
        def it(a):
            return a[t[:, 0]] * b[:, 0:1] + a[t[:, 1]] * b[:, 1:2] + a[t[:, 2]] * b[:, 2:3]
        self.tri = tid[self.mask]
        self.pos = it(mesh['P'])
        n = it(N)
        self.nrm = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
        self.olduv = it(mesh['olduv'])
        self.chart = mesh['chart'][self.tri]
        self.eye = mesh['eye'][self.tri]
        self.n = len(self.tri)

    def image(self, vals, fill=0.0):
        vals = np.asarray(vals, np.float32)
        shape = (self.res, self.res) + vals.shape[1:]
        img = np.full(shape, fill, np.float32)
        img[self.yx] = vals
        return img


def neighbour_vote(src_pos, src_nrm, src_w, dst_pos, dst_nrm, radius, chunk=200000):
    """Gaussian, normal-aware weighted average of src_w (n,k) at dst points; seam-free (3D)."""
    tree = cKDTree(src_pos)
    out = np.zeros((len(dst_pos), src_w.shape[1]), np.float32)
    sig2 = (radius / 2.0) ** 2
    for s in range(0, len(dst_pos), chunk):
        p = dst_pos[s:s + chunk]
        lst = tree.query_ball_point(p, radius, workers=-1)
        lens = np.fromiter((len(x) for x in lst), np.int64, len(lst))
        if lens.sum() == 0:
            continue
        cols = np.concatenate([np.asarray(x, np.int64) for x in lst])
        rows = np.repeat(np.arange(len(lst)), lens)
        d2 = ((src_pos[cols] - p[rows]) ** 2).sum(1)
        w = np.exp(-d2 / sig2) * np.clip((src_nrm[cols] * dst_nrm[s:s + chunk][rows]).sum(1), 0, 1) ** 2
        acc = np.zeros((len(lst), src_w.shape[1]), np.float64)
        np.add.at(acc, rows, src_w[cols] * w[:, None])
        ws = np.bincount(rows, weights=w, minlength=len(lst))[:, None]
        out[s:s + chunk] = (acc / np.maximum(ws, 1e-9)).astype(np.float32)
    return out


def kmeans(X, k, iters=30, seed=0, sample=200000):
    rng = np.random.default_rng(seed)
    S = X[rng.choice(len(X), min(sample, len(X)), replace=False)]
    C = [S[rng.integers(len(S))]]
    for _ in range(k - 1):
        d = np.min(((S[:, None, :] - np.array(C)[None]) ** 2).sum(-1), 1)
        C.append(S[rng.choice(len(S), p=d / d.sum())])
    C = np.array(C)
    for _ in range(iters):
        lab = np.argmin(((S[:, None, :] - C[None]) ** 2).sum(-1), 1)
        for j in range(k):
            if (lab == j).any():
                C[j] = S[lab == j].mean(0)
    lab = np.empty(len(X), np.int64)
    for s in range(0, len(X), 500000):
        lab[s:s + 500000] = np.argmin(((X[s:s + 500000, None, :] - C[None]) ** 2).sum(-1), 1)
    return C, lab


# design regions of Rushing Currents (seed colours read off the user's albedo; refined by the data)
ROLES = [('teal_shell', (132, 200, 213)), ('white', (228, 224, 224)), ('blue_body', (67, 102, 201)),
         ('gold_trim', (205, 160, 90)), ('brown_plate', (120, 100, 85)), ('navy_under', (62, 68, 100)),
         ('maroon_mouth', (100, 60, 84)), ('cannon_bore', (50, 50, 48)), ('ink', (18, 18, 20)),
         ('pink_tongue', (190, 120, 135))]
INK = 8


def classify(lab, iters=3):
    """Nearest design colour in Lab, seeds refined a few times (design kept, noise snapped)."""
    C = to_lab(np.array([c for _, c in ROLES], np.float64) / 255.0)
    for it in range(iters + 1):
        lbl = np.empty(len(lab), np.int64)
        for s in range(0, len(lab), 500000):
            lbl[s:s + 500000] = np.argmin(((lab[s:s + 500000, None, :] - C[None]) ** 2).sum(-1), 1)
        if it < iters:
            for j in range(len(C)):
                if (lbl == j).sum() > 50:
                    C[j] = 0.5 * C[j] + 0.5 * lab[lbl == j].mean(0)      # stay near the design seed
    return lbl, C


def load_mesh():
    d = dict(np.load(OUT / 'vj-mesh.npz'))
    m = zt.read_meshes(str(SRC / 'pm0881_00_00.trmsh'))[0]
    N = m.attrs['NORMAL'][d['src']].astype(np.float64)
    return d, N


def palette():
    """Stage 1: palette clusters + swatch sheet for review (cache/palette.npz, palette.png)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    mesh, N = load_mesh()
    T = Texels(WRK, mesh, N)
    alb = bntx('body_a_alb')
    col = VA.sample(alb, T.olduv)[:, :3]
    lab = to_lab(col)
    body = ~T.eye
    lbl, C = classify(lab[body])
    K = len(ROLES)
    full = np.full(T.n, -1)
    full[body] = lbl
    area = np.bincount(lbl, minlength=K) / body.sum()
    rgb = np.array([np.median(col[body][lbl == j], 0) for j in range(K)])
    np.savez(CACHE / 'palette.npz', C=C, rgb=rgb, area=area)
    sheet = Image.new('RGB', (K * 64, 80), (255, 255, 255))
    from PIL import ImageDraw
    dr = ImageDraw.Draw(sheet)
    for j in range(K):
        dr.rectangle([j * 64, 0, j * 64 + 63, 60], fill=tuple(int(x * 255) for x in rgb[j]))
        dr.text((j * 64 + 4, 62), '%d %.1f%%' % (j, 100 * area[j]), fill=(0, 0, 0))
    sheet.save(OUT / 'palette.png')
    img = T.image(np.where(full[:, None] >= 0, rgb[np.maximum(full, 0)], 0))
    Image.fromarray((img * 255).astype(np.uint8)).save(OUT / 'palette_labels.png')
    for j in range(K):
        log(j, (rgb[j] * 255).round().astype(int).tolist(), 'area %.2f%%' % (100 * area[j]), 'L %.0f' % C[j][0])


# ---------------------------------------------------------------- rebuild
R_VOTE = 0.05        # region denoise radius (world units; 1024 texel = 0.0126)
R_UP = 0.025         # 1024 -> 2048 evaluation radius
BETA = 16.0          # contour sharpness (softmax temperature on vote fractions)
SEAM_W = 0.010       # plate border line width (world, ~1.6 px at 2048)
CREASE_W = 0.009     # crease line width
SEAM_ROLES = ('teal_shell', 'brown_plate', 'gold_trim')
LINE_DARK = 0.35     # line colour = local colour * this (linear): tinted, never black
AO_DIRS = 64
SPOT_RGB = (236, 248, 250)   # shell spots: near-white with a cool tint (rare: same)
INK_DL = 16.0        # ink = at least this much darker (Lab L) than the region colour
INK_MIN = 14         # drop ink specks smaller than this many 2048 texels


def role(name):
    return [n for n, _ in ROLES].index(name)


def dots_and_unknown(T, lbl):
    """White blobs that are small and sit in teal -> shell spots (returned as discs); ink and spots are
    'unknown' for region voting so the surrounding colour closes over them."""
    W = role('white')
    teal = role('teal_shell')
    # spots: brighter than the shell (cores are 'white', their soft rims light teal)
    L = to_lab(T.col)[:, 0]
    tealish = np.isin(lbl, (W, teal))
    idx = np.where(tealish & (L > 86))[0]
    tex = 1.0 / (158.6 * T.res / RES)
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    pairs = cKDTree(T.pos[idx]).query_pairs(1.6 * tex, output_type='ndarray')
    g = sp.coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(idx), len(idx)))
    nc, comp = connected_components(g, directed=False)
    tree = cKDTree(T.pos)
    discs, dot_tex = [], np.zeros(T.n, bool)
    for c in range(nc):
        mem = idx[comp == c]
        if len(mem) > 120 or len(mem) < 2:
            continue
        cen = T.pos[mem].mean(0)
        rad = np.sqrt(len(mem) * tex * tex / np.pi) * 1.15
        ring = tree.query_ball_point(cen, rad + 3 * tex)
        ring = np.asarray([r for r in ring if L[r] <= 86], np.int64)
        if len(ring) == 0 or (lbl[ring] == teal).mean() < 0.6:
            continue
        mem = np.asarray(tree.query_ball_point(cen, rad + tex), np.int64)
        n = T.nrm[mem].mean(0)
        discs.append((cen, n / (np.linalg.norm(n) + 1e-9), max(rad * 1.6, 0.02)))
        dot_tex[mem] = True
    return discs, dot_tex


MIN_ISLAND = {'white': 4, 'gold_trim': 40, 'pink_tongue': 40, 'teal_shell': 160, 'blue_body': 160}   # 1024 texels; others 320


def small_islands(T, L):
    """False for texels in a connected same-label patch (3D) smaller than the label's minimum."""
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    tex = 1.0 / (158.6 * T.res / RES)
    keep = np.ones(T.n, bool)
    for j, (name, _) in enumerate(ROLES):
        idx = np.where(L == j)[0]
        if len(idx) == 0:
            continue
        if j == INK:
            keep[idx] = False
            continue
        pairs = cKDTree(T.pos[idx]).query_pairs(1.6 * tex, output_type='ndarray')
        g = sp.coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(idx), len(idx)))
        _, comp = connected_components(g, directed=False)
        cnt = np.bincount(comp)
        keep[idx[cnt[comp] < MIN_ISLAND.get(name, 320)]] = False
    return keep


def crease_lines(mesh, angle=40.0):
    """Sample points along sharp concave mesh creases (welded topology): real folds get thin lines."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from VJ_mesh import weld_mesh
    P = mesh['P']
    Pw, W = weld_mesh(P, mesh['tri'])
    fn = np.cross(Pw[W[:, 1]] - Pw[W[:, 0]], Pw[W[:, 2]] - Pw[W[:, 0]])
    fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
    e = np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]])
    f = np.tile(np.arange(len(W)), 3)
    opp = np.concatenate([W[:, 2], W[:, 0], W[:, 1]])
    key = np.sort(e, 1)
    order = np.lexsort((key[:, 1], key[:, 0]))
    ks = key[order]
    same = (ks[1:] == ks[:-1]).all(1)
    i0, i1 = order[:-1][same], order[1:][same]
    cosang = (fn[f[i0]] * fn[f[i1]]).sum(1)
    sharp = cosang < np.cos(np.radians(angle))
    # concave: the opposite vertex of face 2 lies in front of face 1
    concave = ((Pw[opp[i1]] - Pw[e[i0, 0]]) * fn[f[i0]]).sum(1) > 0
    sel = sharp & concave
    a, b = Pw[e[i0[sel], 0]], Pw[e[i0[sel], 1]]
    pts = [a + (b - a) * t for t in np.linspace(0, 1, 6)]
    nrm = fn[f[i0[sel]]] + fn[f[i1[sel]]]
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    return np.concatenate(pts), np.tile(nrm, (6, 1)), int(sel.sum())


def ao_bake(pos, nrm, src_pos, dirs=AO_DIRS, grid=448, bias=0.025):
    """Ambient occlusion from depth maps: for each direction, max depth of the surface splatted into an
    orthographic grid; a point is open towards d if nothing lies further along d in its cell."""
    i = np.arange(dirs) + 0.5
    phi = np.arccos(1 - 2 * i / dirs)
    th = np.pi * (1 + 5 ** 0.5) * i
    D = np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)
    lo, hi = src_pos.min(0), src_pos.max(0)
    ext = np.linalg.norm(hi - lo) / 2 * 1.02
    cen = (lo + hi) / 2
    vis = np.zeros(len(pos)); wsum = np.zeros(len(pos))
    p = pos + nrm * 0.015
    for d in D:
        a = np.cross(d, [0, 1, 0] if abs(d[1]) < 0.9 else [1, 0, 0]); a /= np.linalg.norm(a)
        b = np.cross(d, a)
        def cell(q):
            x = ((q - cen) @ a / ext * 0.5 + 0.5) * grid
            y = ((q - cen) @ b / ext * 0.5 + 0.5) * grid
            return np.clip(x.astype(int), 0, grid - 1) * grid + np.clip(y.astype(int), 0, grid - 1)
        g = np.full(grid * grid, -np.inf)
        np.maximum.at(g, cell(src_pos), (src_pos - cen) @ d)
        g = g.reshape(grid, grid)
        g2 = g.copy()                                               # close pinholes
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            g2 = np.maximum(g2, np.minimum(np.roll(g, (dx, dy), (0, 1)), g))
        g = g2.reshape(-1)
        cosw = np.clip(nrm @ d, 0, None)
        open_ = ((p - cen) @ d) >= g[cell(p)] - bias
        vis += open_ * cosw
        wsum += cosw
    return vis / np.maximum(wsum, 1e-9)


def seam_lines(T2, L2, discs_unused=None):
    """Distance (world) from each texel to the nearest texel of a different seam role, normal-aware."""
    D = np.full(T2.n, np.inf)
    ids = [role(r) for r in SEAM_ROLES]
    for a in ids:
        ia = np.where(L2 == a)[0]
        ib = np.where(np.isin(L2, ids) & (L2 != a))[0]
        if len(ia) == 0 or len(ib) == 0:
            continue
        d, j = cKDTree(T2.pos[ib]).query(T2.pos[ia], k=4, distance_upper_bound=SEAM_W * 2, workers=-1)
        ok = np.isfinite(d)
        jj = np.where(ok, j, 0)
        nd = (T2.nrm[ib][jj] * T2.nrm[ia][:, None, :]).sum(-1)
        d = np.where(ok & (nd > 0.3), d, np.inf).min(1)
        D[ia] = np.minimum(D[ia], d)
    return D


def eye_decal(alb, T2):
    """Old eye decal re-sampled 2x (Lanczos + halo-clamped unsharp, as VI) at the eye texels."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from VJ_mesh import EYE_RECT
    H, W = alb.shape[:2]
    x0, y0, x1, y1 = EYE_RECT
    box = (int(x0 * W) - 4, int(y0 * H) - 4, int(x1 * W) + 4, int(y1 * H) + 4)
    crop = Image.fromarray((alb * 255).astype(np.uint8)).crop(box)
    up = crop.resize((crop.width * 4, crop.height * 4), Image.LANCZOS).convert('RGB')
    a = np.asarray(up, np.float32)
    b = np.asarray(up.filter(ImageFilter.GaussianBlur(2.4)), np.float32)
    lo = np.asarray(up.filter(ImageFilter.MinFilter(7)), np.float32)
    hi = np.asarray(up.filter(ImageFilter.MaxFilter(7)), np.float32)
    s = np.clip(a + 1.1 * (a - b), lo, hi) / 255.0
    m = T2.eye
    uv = T2.olduv[m]
    loc = np.stack([(uv[:, 0] * W - box[0]) / crop.width, (uv[:, 1] * H - box[1]) / crop.height], 1)
    return m, VA.sample(s, loc)


def main():
    TEX.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    mesh, N = load_mesh()
    T1 = Texels(WRK, mesh, N)
    T2 = Texels(RES, mesh, N)
    log('texels', T1.n, T2.n)
    alb = bntx('body_a_alb')
    rare = bntx('body_a_rare_alb')
    col1 = VA.sample(alb, T1.olduv)[:, :3]
    lbl1, _ = classify(to_lab(col1))
    T1.col = col1
    discs, dot1 = dots_and_unknown(T1, lbl1)
    log('shell spots', len(discs))
    K = len(ROLES)
    onehot = np.zeros((T1.n, K), np.float32)
    known = (lbl1 != INK) & ~dot1
    onehot[np.where(known)[0], lbl1[known]] = 1
    S1 = neighbour_vote(T1.pos, T1.nrm, onehot, T1.pos, T1.nrm, R_VOTE)
    S1 /= np.maximum(S1.sum(1, keepdims=True), 1e-6)
    # drop small stray islands (brush strokes, smear flecks): they become 'unknown' and get filled
    L1 = S1.argmax(1)
    keep = small_islands(T1, L1)
    onehot = np.zeros((T1.n, K), np.float32)
    onehot[np.where(keep)[0], L1[keep]] = 1
    S1 = neighbour_vote(T1.pos, T1.nrm, onehot, T1.pos, T1.nrm, R_VOTE * 0.6)
    S1 /= np.maximum(S1.sum(1, keepdims=True), 1e-6)
    log('vote 1024 done; islands removed', int((~keep).sum()))
    S2 = neighbour_vote(T1.pos, T1.nrm, S1, T2.pos, T2.nrm, R_UP)
    S2 /= np.maximum(S2.sum(1, keepdims=True), 1e-6)
    L2 = S2.argmax(1)
    log('vote 2048 done')
    # flat design colours per region (median of confident texels), normal and rare
    conf = (S1.max(1) > 0.9) & known & ~T1.eye
    rcol1 = VA.sample(rare, T1.olduv)[:, :3]
    flat, flat_r = np.zeros((K, 3)), np.zeros((K, 3))
    for j in range(K):
        m = conf & (lbl1 == j)
        if m.sum() < 20:
            m = lbl1 == j
        flat[j] = np.median(col1[m], 0) if m.any() else np.array(ROLES[j][1]) / 255.0
        flat_r[j] = np.median(rcol1[m], 0) if m.any() else flat[j]
    # ink colour layer source (2048 raw sample)
    # ink = darker than the region's flat colour (relative, so gold rings and brown cracks both count)
    # linework layer 1: real mesh creases (concave folds), constant thin width
    cp, cn, ncr = crease_lines(mesh)
    tex = 1.0 / 158.6
    ink_a = np.zeros(T2.n)
    if len(cp):
        d, j = cKDTree(cp).query(T2.pos, k=1, distance_upper_bound=CREASE_W * 2, workers=-1)
        ok = np.isfinite(d)
        jj = np.where(ok, j, 0)
        ok &= (cn[jj] * T2.nrm).sum(1) > 0.2
        ink_a = np.where(ok, np.clip((CREASE_W / 2 - d) / tex + 0.5, 0, 1), 0)
    ink_a[np.isin(L2, (role('cannon_bore'), role('maroon_mouth')))] = 0
    log('crease lines: %d edges' % ncr)
    # AO (1024 bake, smoothed, then 2048)
    ao1 = ao_bake(T1.pos, T1.nrm, T1.pos)
    ao1 = neighbour_vote(T1.pos, T1.nrm, ao1[:, None].astype(np.float32), T1.pos, T1.nrm, 0.03)[:, 0]
    ao2 = neighbour_vote(T1.pos, T1.nrm, ao1[:, None].astype(np.float32), T2.pos, T2.nrm, R_UP)[:, 0]
    ao2 = np.clip(ao2 / np.percentile(ao2, 95), 0, 1)
    log('ao done', np.percentile(ao2, [5, 50]).round(2))
    D = seam_lines(T2, L2)
    tex = 1.0 / 158.6
    seam_a = np.clip((SEAM_W / 2 - (D - tex / 2)) / tex + 0.5, 0, 1)
    seam_a[~np.isfinite(D)] = 0
    log('seams done')
    ys = T2.pos[:, 1]
    grad = 0.95 + 0.07 * np.clip((ys - ys.min()) / np.ptp(ys), 0, 1)
    eye_m, eye_c = eye_decal(alb, T2)
    eye_mr, eye_cr = eye_decal(rare, T2)
    np.savez_compressed(CACHE / 'labels2048.npz', tri=T2.tri, L2=L2, seam_a=seam_a.astype(np.float32),
                        ink_a=ink_a.astype(np.float32), ao2=ao2.astype(np.float32),
                        discs=np.array([np.r_[c, n, r] for c, n, r in discs]) if discs else np.zeros((0, 7)),
                        flat=flat, flat_r=flat_r)
    outs = {}
    for tag, pal, ec in (('alb', flat, eye_c), ('rare_alb', flat_r, eye_cr)):
        lin = srgb_to_lin(pal)
        w = np.exp(BETA * (S2 - S2.max(1, keepdims=True)))
        w /= w.sum(1, keepdims=True)
        c = w @ lin
        # shell spots as discs
        white = srgb_to_lin(np.array(SPOT_RGB) / 255.0)
        if discs:
            tree = cKDTree(T2.pos)
            for cen, n, rad in discs:
                ids = np.asarray(tree.query_ball_point(cen, rad + tex), np.int64)
                if len(ids) == 0:
                    continue
                ids = ids[(T2.nrm[ids] @ n) > 0.5]
                d = np.linalg.norm(T2.pos[ids] - cen, axis=1)
                a = np.clip((rad - d) / tex + 0.5, 0, 1)[:, None]
                c[ids] = c[ids] * (1 - a) + white * a
        line = c * LINE_DARK
        c = c * (1 - seam_a[:, None]) + line * seam_a[:, None]
        c = c * (1 - ink_a[:, None]) + (c * LINE_DARK) * ink_a[:, None]
        c = c * (0.86 + 0.14 * ao2[:, None]) * grad[:, None]
        # eye decal over the flat body: background blue of the decal fades into the body colour
        dl = srgb_to_lin(ec)
        el = to_lab(ec)
        near = np.linalg.norm(el - to_lab(pal[role('blue_body')][None])[0], axis=1) < 25
        bg = np.median(ec[near], 0) if near.sum() > 50 else np.median(ec, 0)
        de = np.linalg.norm(el - to_lab(bg[None])[0], axis=1)
        wa = np.clip((de - 8) / 10, 0, 1)[:, None]
        c[eye_m] = c[eye_m] * (1 - wa) + dl * wa
        img = T2.image(lin_to_srgb(c))
        img = VA.dilate(img, T2.mask, steps=24)
        outs[tag] = img
        Image.fromarray((np.dstack([img, np.ones(img.shape[:2])]) * 255 + 0.5).astype(np.uint8), 'RGBA').save(TEX / (tag + '.png'))
        log(tag, 'written')
    # AO map 1024
    ao_img = VA.dilate(T1.image(ao1 / np.percentile(ao1, 95))[..., None], T1.mask, steps=16)[..., 0]
    Image.fromarray((np.clip(ao_img, 0, 1) * 255 + 0.5).astype(np.uint8), 'L').save(TEX / 'ao.png')
    # normal map 1024 from height (seams + ink grooves), per-chart finite differences at 2048
    h = T2.image(-(0.8 * seam_a + 0.5 * ink_a))
    ch = T2.image(T2.chart.astype(np.float32), fill=-1)
    from scipy.ndimage import gaussian_filter
    hb = gaussian_filter(h, 0.8)
    gx = np.zeros_like(h); gy = np.zeros_like(h)
    same_x = (ch[:, 2:] == ch[:, :-2]) & (ch[:, 1:-1] >= 0)
    same_y = (ch[2:, :] == ch[:-2, :]) & (ch[1:-1, :] >= 0)
    gx[:, 1:-1] = np.where(same_x, (hb[:, 2:] - hb[:, :-2]) / 2, 0)
    gy[1:-1, :] = np.where(same_y, (hb[2:, :] - hb[:-2, :]) / 2, 0)
    k = 1.6
    nx, ny = -k * gx, k * gy          # +x along +u, +y along +v (game orientation: image up)
    nz = np.ones_like(nx)
    ln = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    nimg = np.dstack([nx / ln, ny / ln, nz / ln]) * 0.5 + 0.5
    nimg[~T2.mask] = (0.5, 0.5, 1.0)
    nimg = nimg.reshape(RES // 2, 2, RES // 2, 2, 3).mean((1, 3))
    Image.fromarray((nimg * 255 + 0.5).astype(np.uint8), 'RGB').save(TEX / 'nrm.png')
    import za_import
    uvg = mesh['uv'].copy()
    uvg[:, 1] = 1 - uvg[:, 1]
    Tg = za_import.compute_tangents(mesh['P'], N, uvg, mesh['tri'].reshape(-1))
    np.save(OUT / 'vj-tangents.npy', np.asarray(Tg, np.float32))
    rep = {'roles': {ROLES[j][0]: {'alb': (flat[j] * 255).round().astype(int).tolist(),
                                   'rare': (flat_r[j] * 255).round().astype(int).tolist(),
                                   'area_pct': round(float(100 * (L2 == j).mean()), 2)} for j in range(K)},
           'shell_spots': len(discs), 'ink_area_pct': round(float(100 * (ink_a > 0.5).mean()), 2),
           'seam_area_pct': round(float(100 * (seam_a > 0.5).mean()), 2)}
    (OUT / 'vj-tex-report.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    log('done', json.dumps(rep)[:300])


if __name__ == '__main__':
    if sys.argv[1:2] == ['palette']:
        palette()
    else:
        main()



