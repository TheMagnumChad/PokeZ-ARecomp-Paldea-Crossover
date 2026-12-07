"""W10I (Blender, private): W10H uniforms with the Summer/Autumn tie seated in the collar and the vest V, and the
Autumn vest given Violet's quilted surface.

blender -b --factory-startup --python W10I_build.py -- <job.json>

User review of w10d-uva-05 / naranja-05 (2026-12-01):
  * "the tie needs work on the Summer and Autumn models": "the tie is still clipping through the clothing or
    sitting above the collar"; "it overlaps the edge of the vest everywhere it touches the vest"; and the neckband
    must stay: without it the tie does not "go around the neck of the character".
  * "the Autumn vests ... are very untextured compared to the Violet versions". There is no argyle in SV: Violet's
    Autumn vest (`drs7002` tops02, player's copy) is a quilted puffer vest. Its quilting is in its normal map
    (puffed horizontal channels, centre zip line, pocket welts) and, faintly, in its albedo and AO.

Measured on the W10H build (p2 rest pose; the tie is the stock Blazer & Shirt tie, made for the Blazer's high collar):
  * Neckband: four wing pieces at y 1.30-1.31 that wrap the neck. Summer kept them, but they lie ON the blouse
    collar leaves (purple wedges above the knot, f04680). Autumn (W10G) dropped them, so its knot ends in a flat
    open rim with nothing round the neck (f05520).
  * Knot: stands ~20 mm in front of the blouse (back z +20 mm at y 1.294, blouse front z 0): it sits on top of the
    collar points from the front and floats as a separate piece from the side (f05320).
  * Autumn V: the knit vest's V band sits only ~2 mm proud of the blouse at the V and there is no blouse surface
    under the vest, so the blade (blouse + 3 mm) lay on top of the band edge wherever it met it (y 1.215: band z
    61 mm, tie 63 mm; y 1.198: band 73, tie 74): the stepped purple overlap at the V in f05520.

W10I fix (Summer and Autumn, every LOD; Spring/Winter, crests and colours are W10H's code, unchanged):
  1. Neckband kept (re-added on Autumn): placed radially round the neck axis, each wing lies on the shirt (just
     outside the outermost skin / non-collar surface on its ray) and under the collar leaf wherever one covers it,
     NECKBAND_GAP_M from each. So the band shows between the knot and the collar and runs under the collar, as a
     tie band does, instead of lying on top of the collar (-05 Summer) or being absent (-05 Autumn).
     Autumn (pointed collar): the knot fills the collar's V opening at its top, so a band round the neck shows
     nowhere (user: "the autumn one still has no neckband"). Its wing pieces are laid as the band from each knot
     corner up the inside of the collar point into the collar notch (visible), then round the neck under the collar
     (seat_neckband_v).
  2. Knot (kept at its stock height; the user prefers a visible neckband to a stretched knot): per 4 mm height band the tie moves back so its rearmost visible vertex sits TIE_BACK_GAP_M in front of
     the garment under it (faded out below KNOT_FADE_Y on Summer), and its top KNOT_PINCH_M is drawn onto the shirt,
     so the knot runs into the collar instead of standing off it.
  3. Collar tuck: tie vertices covered (front view) by a collar island (a garment UV island wholly in the neck zone,
     wider than a button) go between that collar leaf and the surface behind it.
  4. Autumn blade: in the V opening it lies BLADE_GAP_M on the blouse and clears the blouse just below each vertex;
     under the vest it stays >= 1.5 mm behind the vest front but in front of the open blouse just above it. (At the
     V notch the blouse curls forward ~4 mm per 5 mm; without this the blade triangles dipped behind the curl and
     the tie looked cut short above the V tip.)
  5. Cover lift (both seasons): the covering surfaces, i.e. the vest's stock-layered triangles and the collar
     leaves (never a vertex the blouse/placket also uses), are lifted locally so their front is >= VEST_OVER_M in
     front of the tie wherever the tie runs under them or within 3 mm of their edge, with a smooth 6 mm falloff
     (largest lift reported). So the V band and the collar points always lie over the tie (-05 and the first W10I
     try showed the tie on top of the band edge at the V and flecks on the thin collar-leaf edge at the notch).
  The posed check (bind, arms down 45/70) reports open tie vertices behind the garment, hidden ones showing
  through the vest or a collar, and neckband vertices inside the shirt/neck or through the collar.

Autumn vest surface (`vest_detail`, every edition, both bodies): through the existing texel projection onto
Violet's vest (tops02 faces, vest-coloured texels only), each Z-A vest body-panel texel takes
  * Violet's normal-map detail: the Violet tangent normal is taken to world space in Violet's frame, rotated by the
    minimal rotation from Violet's surface normal to the Z-A one, re-expressed in the Z-A tangent frame (both
    frames from dP/du, dP/dv of the same image-space UVs, so the shared normal-map convention cancels) and
    whiteout-blended with the stock knit normal;
  * Violet's AO and albedo luminance relative to their local means (quilting seams, welts) as multipliers.
Trim, crest, blouse and the other seasons are untouched; the crest is drawn afterwards on top as before.
"""
import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector  # noqa: F401  (Blender)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W10H_build as WH  # noqa: E402
import W10F_build as WF  # noqa: E402
import W10D_build as WD  # noqa: E402
import W10D_pose as PO  # noqa: E402
import W10C_build as WB  # noqa: E402
import W10C_tex as T  # noqa: E402

lin = WD.lin
LUM = WH.LUM
TIE_SEASONS = {'summer', 'autumn'}
TIE_BACK_GAP_M = 0.0015      # knot back this far in front of the garment under it (its open shell must not gape)
BLADE_GAP_M = 0.0012         # Autumn blade in the V opening: rearmost vertex this far in front of the blouse
OPEN_MIN_M = 0.001           # every visible tie vertex at least this far in front of the garment
TUCK_GAP_M = 0.0015          # tucked vertex: this far behind the collar leaf and in front of what lies behind it
CURL_SAMPLES_M = (0.003, 0.006, 0.009, 0.012)  # blouse sampled this far above/below a blade vertex
UNDER_GAP_M = 0.0015         # hidden blade: at least this far behind the vest front
VEST_OVER_M = 0.002          # vest front at least this far in front of a tie running under it
VEST_LIFT_REACH_M = 0.003    # ... also within this distance of the tie's outline (the band edge overlaps the tie)
VEST_LIFT_FALLOFF_M = 0.006
VEST_LIFT_DEPTH_M = 0.012     # only vest surface at most this far behind the tie (not the back of the vest)
KNOT_FADE_Y = (1.215, 1.245)  # Summer pull-back weight 0 below the first value, 1 above the second
KNOT_PINCH_M = 0.010         # top of the knot drawn onto the garment over this height
NECK_ZONE_Y = 1.24           # a collar island lies wholly above this height ...
COLLAR_MIN_W = 0.03          # ... and is wider than a button
NECKBAND_GAP_M = 0.0015      # neckband: at least this far outside the neck skin and inside the collar
NECKBAND_OFFSET_M = 0.003    # neckband centre this far outside the neck skin
NECKBAND_V_SEASONS = {'autumn'}  # pointed collar over a V opening: the band runs up the collar points' inner edges
NECKBAND_V_VISIBLE = 0.5     # share of each side's wing span laid as the visible strip (knot corner -> notch)
NECKBAND_UNDER_LEAF_M = 0.0015  # the strip's outer edge this far under the collar point
NECKBAND_HALF_W = 0.003      # half the band strip's width (the wing pieces are ~6 mm tall)
VEST_DETAIL_RADIUS = 24      # Violet texels (512 px texture): local mean radius for the AO / albedo ratios
VEST_RATIO_CLAMP = (0.55, 1.30)
VEST_LAB_MATCH = 38.0        # Violet texels within this Lab distance of the vest colour carry the detail
VEST_NORMAL_GAIN = 1.0


def uv_islands(tri, uv):
    """Island id per triangle: vertices sharing a UV position are joined, triangles join their vertices."""
    _, inv = np.unique(np.round(uv, 6), axis=0, return_inverse=True)
    inv = inv.ravel()
    par = np.arange(len(uv))

    def root(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for t in tri:
        for x, y in ((t[0], t[1]), (t[1], t[2])):
            ra, rb = root(int(x)), root(int(y))
            if ra != rb:
                par[ra] = rb
    first = {}
    for i, k in enumerate(inv):
        if k in first:
            ra, rb = root(i), root(first[k])
            if ra != rb:
                par[ra] = rb
        else:
            first[k] = i
    return np.array([root(int(i)) for i in tri[:, 0]])


def components(tri, n):
    par = np.arange(n)

    def root(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for a, b, c in tri:
        for x, y in ((a, b), (b, c)):
            ra, rb = root(int(x)), root(int(y))
            if ra != rb:
                par[ra] = rb
    return np.array([root(i) for i in range(n)])


class Front:
    """Garment (+ skin) surfaces hit by a front ray (along -z) at (x, y): [(z, collar, vest, skin), ...] front
    first. A mesh entry is (pos, tri, collar flags, vest flags[, is_skin])."""

    def __init__(self, meshes):
        A, B, C, col, vst, skn = [], [], [], [], [], []
        for m in meshes:
            pos, tri, collar, vest = m[:4]
            A.append(pos[tri[:, 0]])
            B.append(pos[tri[:, 1]])
            C.append(pos[tri[:, 2]])
            col.append(collar)
            vst.append(vest)
            skn.append(np.full(len(tri), bool(m[4]) if len(m) > 4 else False))
        self.a, self.b, self.c = np.concatenate(A), np.concatenate(B), np.concatenate(C)
        self.col, self.vst, self.skn = np.concatenate(col), np.concatenate(vst), np.concatenate(skn)
        a, b, c = self.a, self.b, self.c
        self.den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
        self.ok = np.abs(self.den) > 1e-12
        self.lo = np.minimum(np.minimum(a[:, :2], b[:, :2]), c[:, :2])
        self.hi = np.maximum(np.maximum(a[:, :2], b[:, :2]), c[:, :2])

    def hits(self, x, y):
        s = self.ok & (self.lo[:, 0] <= x) & (self.hi[:, 0] >= x) & (self.lo[:, 1] <= y) & (self.hi[:, 1] >= y)
        idx = np.nonzero(s)[0]
        if not len(idx):
            return []
        a, b, c, den = self.a[idx], self.b[idx], self.c[idx], self.den[idx]
        w0 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / den
        w1 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / den
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9)
        z = w0 * a[:, 2] + w1 * b[:, 2] + w2 * c[:, 2]
        out = sorted(zip(z[m].tolist(), self.col[idx[m]].tolist(), self.vst[idx[m]].tolist(),
                         self.skn[idx[m]].tolist()), reverse=True)
        merged = []                     # one entry per surface (shared triangle edges hit twice)
        for z_, c_, v_, s_ in out:
            if merged and merged[-1][0] - z_ < 2e-4:
                merged[-1] = (merged[-1][0], merged[-1][1] or c_, merged[-1][2] or v_, merged[-1][3] and s_)
            else:
                merged.append((z_, c_, v_, s_))
        return merged

    def top(self, x, y):
        h = self.hits(x, y)
        return h[0][0] if h else None


def ray_mesh(o, d, pos, tri):
    """Distances t > 0 along the ray o + t d to every triangle it crosses (Moller-Trumbore, vectorised)."""
    a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
    e1, e2 = b - a, c - a
    p = np.cross(d, e2)
    det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
    s = o - a
    u = (s * p).sum(1) * inv
    q = np.cross(s, e1)
    v = (q * d).sum(1) * inv
    t = (e2 * q).sum(1) * inv
    m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
    return np.sort(t[m])


def collar_flags(pos, tri, uv):
    isl = uv_islands(tri, uv)
    flag = np.zeros(len(tri), bool)
    n = 0
    for k in np.unique(isl):
        s = isl == k
        v = pos[np.unique(tri[s])]
        if v[:, 1].min() >= NECK_ZONE_Y and np.ptp(v[:, 0]) >= COLLAR_MIN_W:
            flag |= s
            n += 1
    return flag, n


def knot_weight(y):
    a, b = KNOT_FADE_Y
    t = np.clip((y - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def wing_mask(p):
    """W10G's neckband wing test: separate pieces above the knot, off the centre line (per triangle)."""
    pos = p.pos
    comp = components(p.tri, len(pos))
    tcomp = comp[p.tri[:, 0]]
    out = np.zeros(len(p.tri), bool)
    for k in np.unique(tcomp):
        s = tcomp == k
        v = np.unique(p.tri[s])
        if pos[v, 1].min() > 1.275 and abs(pos[v, 0].mean()) > 0.01 and len(v) < 30:
            out |= s
    return out


def frames(pos, uv, tri):
    """Per-vertex unit normal and tangent frame (T = dP/du, B = dP/dv, image-space UVs), Gram-Schmidt to N."""
    a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
    e1, e2 = b - a, c - a
    du1, dv1 = (uv[tri[:, 1]] - uv[tri[:, 0]]).T
    du2, dv2 = (uv[tri[:, 2]] - uv[tri[:, 0]]).T
    det = du1 * dv2 - du2 * dv1
    r = np.where(np.abs(det) > 1e-12, 1.0 / np.where(np.abs(det) > 1e-12, det, 1), 0)
    Tf = (e1 * dv2[:, None] - e2 * dv1[:, None]) * r[:, None]
    Bf = (e2 * du1[:, None] - e1 * du2[:, None]) * r[:, None]
    Nf = np.cross(e1, e2)
    N, Tv, Bv = (np.zeros_like(pos) for _ in range(3))
    for k in range(3):
        np.add.at(N, tri[:, k], Nf)
        np.add.at(Tv, tri[:, k], Tf / np.maximum(np.linalg.norm(Tf, axis=1, keepdims=True), 1e-12))
        np.add.at(Bv, tri[:, k], Bf / np.maximum(np.linalg.norm(Bf, axis=1, keepdims=True), 1e-12))
    return orthonormal(N, Tv, Bv)


def orthonormal(N, Tv, Bv):
    N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)
    Tv = Tv - N * (Tv * N).sum(-1, keepdims=True)
    Tv = Tv / np.maximum(np.linalg.norm(Tv, axis=-1, keepdims=True), 1e-12)
    Bv = Bv - N * (Bv * N).sum(-1, keepdims=True) - Tv * (Bv * Tv).sum(-1, keepdims=True)
    Bv = Bv / np.maximum(np.linalg.norm(Bv, axis=-1, keepdims=True), 1e-12)
    return N, Tv, Bv


def rotate_min(v, a, b):
    """Rotate vectors v (n x 3) by the minimal rotation taking unit a to unit b (row-wise)."""
    k = np.cross(a, b)
    s = np.linalg.norm(k, axis=1, keepdims=True)
    c = (a * b).sum(1, keepdims=True)
    k = k / np.maximum(s, 1e-12)
    return v * c + np.cross(k, v) * s + k * (k * v).sum(1, keepdims=True) * (1 - c)


def box(a, r):
    """Box filter of radius r (same size, edge-clamped) via cumulative sums."""
    if r < 1:
        return a
    p = np.pad(a, r, mode='edge')
    c = p.cumsum(0)
    c = np.concatenate([np.zeros((1, c.shape[1])), c], 0)
    a1 = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
    c = a1.cumsum(1)
    c = np.concatenate([np.zeros((c.shape[0], 1)), c], 1)
    return (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)


def local_ratio(val, mask, r):
    num, den = val * mask, mask.astype(float)
    for _ in range(3):                         # three box passes ~ Gaussian
        num, den = box(num, max(r // 2, 1)), box(den, max(r // 2, 1))
    mean = num / np.maximum(den, 1e-6)
    return np.clip(np.where(mask, val / np.maximum(mean, 1e-4), 1.0), *VEST_RATIO_CLAMP)


def bilinear(img, uvs):
    h, w = img.shape[:2]
    u = np.clip(uvs[:, 0] * w - 0.5, 0, w - 1.001)
    v = np.clip(uvs[:, 1] * h - 0.5, 0, h - 1.001)
    x0, y0 = u.astype(int), v.astype(int)
    fx, fy = u - x0, v - y0
    if img.ndim == 3:
        fx, fy = fx[:, None], fy[:, None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) +
            img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)


class Outfit(WH.Outfit):
    # ---------------------------------------------------------------- tie
    def overlay(self):
        season = self.recipe['season']
        if season not in TIE_SEASONS:
            return super().overlay()
        wings = {}
        for lod, (parts, _) in self.lods.items():
            for p in parts:
                if p.out_mat == 'necktie':
                    m = wing_mask(p)
                    wings[lod] = p.tri[m].copy()
        super().overlay()                  # Summer: W10D clearance push; Autumn: W10G/H blade under the vest
        info = {}
        self.tie_classes = {}
        for lod, (parts, skin) in self.lods.items():
            under_p = [p for p in parts if not (p.rule or '').startswith('overlay')]
            for p in parts:
                if p.out_mat != 'necktie':
                    continue
                if season == 'autumn':     # W10G dropped the neckband: put it back
                    have = {tuple(t) for t in p.tri.tolist()}
                    add = np.array([t for t in wings[lod].tolist() if tuple(t) not in have], np.int64).reshape(-1, 3)
                    p.tri = np.concatenate([p.tri, add])
                wing_v = set(np.unique(wings[lod]).tolist())
                if lod == '':
                    self.wing_vertices = wing_v
                fr, lay = self.garment_front(under_p, skin)
                res = self.seat_tie(p, fr, lod, wing_v)
                if season in NECKBAND_V_SEASONS:
                    res['neckband'] = self.seat_neckband_v(p, fr, under_p, skin, wings[lod], wing_v)
                else:
                    res['neckband'] = self.seat_neckband(p, under_p, skin, wings[lod])
                res['cover_lift'] = self.lift_cover(p, under_p, lay, wing_v)
                info[f'{p.mesh_name}{lod}'] = res
        self.r['tie_seat'] = info

    def layered(self, q):
        """Per triangle of an Autumn garment part: stock-layered (vest) vs unlayered (blouse)."""
        if q.src != 'vest':
            return np.zeros(len(q.tri), bool)
        m = WD.material_of(self.za, WD.stem(self.body, q.src) + WF.MATFILE.get(q.src, ''), q.material)
        tx = {t['Name']: t['File'] for t in m['Textures']}
        lym = T.decode(WD.tex_path(self.za, WD.stem(self.body, q.src), tx['LayerMaskMap']).read_bytes())[0]
        H, W = lym.shape[:2]
        c = q.uv[q.tri].mean(1)
        L = lym[np.clip((c[:, 1] * H).astype(int), 0, H - 1), np.clip((c[:, 0] * W).astype(int), 0, W - 1)]
        return L[:, :3].max(1) >= 128

    def garment_front(self, under_p, skin):
        meshes, lay = [], {}
        for q in under_p:
            flag, _ = collar_flags(q.pos, q.tri, q.uv)
            lay[id(q)] = self.layered(q)
            meshes.append((q.pos, q.tri, flag & ~lay[id(q)], lay[id(q)]))
        z = np.zeros(len(skin.tri), bool)
        meshes.append((skin.pos, skin.tri, z, z, True))
        return Front(meshes), lay

    def seat_tie(self, p, fr, lod, wing_v):
        autumn = self.recipe['season'] == 'autumn'
        pos = p.pos
        used = np.unique(p.tri)
        movable = np.array([i for i in used if i not in wing_v and (autumn or pos[i, 1] > KNOT_FADE_Y[0])], int)
        kind, hits = {}, {}
        for i in movable:
            h = fr.hits(pos[i, 0], pos[i, 1])
            hits[i] = h
            kind[i] = 'free' if not h else 'under' if h[0][2] else 'tuck' if h[0][1] else 'neck' if h[0][3] else 'open'
        # 1. per 4 mm band: the rearmost open vertex sits on the garment (knot: TIE_BACK_GAP_M, Autumn blade in
        # the V opening: BLADE_GAP_M); Summer's blade keeps W10D's placement (fade below the knot)
        band = 0.004
        ys = pos[movable, 1]
        b0 = ys.min()
        nb = int((ys.max() - b0) / band) + 1
        centres = b0 + (np.arange(nb) + 0.5) * band
        want = np.where(centres > KNOT_FADE_Y[1], TIE_BACK_GAP_M, BLADE_GAP_M if autumn else TIE_BACK_GAP_M)
        gap = np.full(nb, np.inf)
        for i in movable:
            if kind[i] == 'open':
                k = int((pos[i, 1] - b0) / band)
                gap[k] = min(gap[k], pos[i, 2] - (hits[i][0][0] + want[k]))
        have = np.isfinite(gap)
        shift = np.zeros(len(movable))
        if have.any():
            gap = np.interp(centres, centres[have], gap[have])
            sm = np.convolve(np.pad(gap, 1, mode='edge'), np.ones(3) / 3, mode='valid')
            d = np.interp(pos[movable, 1], centres, sm)
            w = np.ones(len(movable)) if autumn else knot_weight(pos[movable, 1])
            shift = np.where(d > 0, d * w, d)
            pos[movable, 2] -= shift
        # 2. knot top pinch onto the shirt
        open_ids = [i for i in movable if kind[i] == 'open']
        pinched = 0
        if open_ids:
            ytop = max(pos[i, 1] for i in open_ids)
            for i in open_ids:
                s = np.clip((pos[i, 1] - (ytop - KNOT_PINCH_M)) / KNOT_PINCH_M, 0, 1)
                if s <= 0:
                    continue
                s = s * s * (3 - 2 * s)
                target = hits[i][0][0] + TIE_BACK_GAP_M
                if pos[i, 2] > target:
                    pos[i, 2] += (target - pos[i, 2]) * s
                    pinched += 1
        # 3. collar tuck / hidden blade under the vest / open minimum
        tucked = tight = under = lifted = 0
        for i in movable:
            h = hits[i]
            if kind[i] == 'tuck':
                zc = h[0][0]
                behind = [e[0] for e in h[1:] if e[0] < zc - 0.001]
                lo = (behind[0] + TUCK_GAP_M) if behind else zc - 0.008
                hi = zc - TUCK_GAP_M
                if lo > hi:
                    pos[i, 2] = (lo + hi) / 2
                    tight += 1
                else:
                    pos[i, 2] = min(max(pos[i, 2], lo), hi)
                tucked += 1
            elif kind[i] == 'neck':              # the open notch: lies on the neck like the band
                pos[i, 2] = h[0][0] + NECKBAND_OFFSET_M
            elif kind[i] == 'under':
                # behind the vest front, but in front of the open blouse just above it: at the V notch the blouse
                # curls forward (~4 mm per 5 mm), and the triangle up to the last visible row must not dip behind it
                x, y = pos[i, 0], pos[i, 1]
                above = [fr.hits(x, y + dy) for dy in CURL_SAMPLES_M]
                above = [a[0][0] for a in above if a and not a[0][2]]
                lo = (max(above) + OPEN_MIN_M) if above else -1.0
                hi = h[0][0] - UNDER_GAP_M
                pos[i, 2] = (lo + hi) / 2 if lo > hi else min(max(pos[i, 2], lo), hi)
                under += 1
            elif kind[i] == 'open':
                # in front of the garment here and just below (the same curl, seen from the visible side)
                x, y = pos[i, 0], pos[i, 1]
                below = [fr.hits(x, y - dy) for dy in CURL_SAMPLES_M]
                below = [b[0][0] for b in below if b and not b[0][2] and not b[0][1]]
                need = max([h[0][0]] + below) + OPEN_MIN_M
                if pos[i, 2] < need:
                    pos[i, 2] = need
                    lifted += 1
        p.set_pos(pos)
        if lod == '':
            self.tie_classes = {int(i): kind[i] for i in movable}
        top_open = [pos[i, 1] for i in movable if kind[i] == 'open']
        return {'movable_vertices': int(len(movable)), 'tucked_under_collar': tucked, 'tuck_tight': tight,
                'under_vest': under, 'open_lifted': lifted, 'top_pinched': pinched,
                'on_neck': sum(1 for v in kind.values() if v == 'neck'),
                'max_pull_back_m': round(float(max(shift.max(), 0)), 4) if len(shift) else 0.0,
                'max_push_forward_m': round(float(max(-shift.min(), 0)), 4) if len(shift) else 0.0,
                'top_visible_y': round(float(max(top_open)), 4) if top_open else None}

    def neck_axis(self, skin):
        sp = skin.pos
        ring = sp[(sp[:, 1] > 1.28) & (sp[:, 1] < 1.34) & (np.abs(sp[:, 0]) < 0.08)]
        return float((ring[:, 0].min() + ring[:, 0].max()) / 2), float((ring[:, 2].min() + ring[:, 2].max()) / 2)

    def radial(self, cx, cz, x, y, z, under_p, skin):
        """At the vertex's angle round the neck axis and its height: (vertex radius, outer neck-skin radius,
        [(radius, is_collar) of every garment surface outside the skin, inner first], ray direction)."""
        d = np.array([x - cx, 0.0, z - cz])
        r = float(np.linalg.norm(d))
        d /= max(r, 1e-9)
        o = np.array([cx, y, cz])
        ts = ray_mesh(o, d, skin.pos, skin.tri)
        rs = float(ts.max()) if len(ts) else None
        out = []
        for q in under_p:
            flag = self._collar_cache.get(id(q))
            if flag is None:
                flag = self._collar_cache[id(q)] = collar_flags(q.pos, q.tri, q.uv)[0]
            for sel, is_c in ((flag, True), (~flag, False)):
                if sel.any():
                    out += [(float(t), is_c) for t in ray_mesh(o, d, q.pos, q.tri[sel])]
        out = sorted(v for v in out if rs is None or v[0] > rs + 0.0005)
        return r, rs, out, d

    def seat_neckband(self, p, under_p, skin, wtri):
        """Wings = the tie's neckband. Each wing lies on the shirt (NECKBAND_GAP_M outside the outermost skin or
        non-collar garment surface below the first collar surface on its ray from the neck axis) and so passes
        under the collar leaf wherever one covers it (NECKBAND_GAP_M inside it); where no collar covers it, it shows
        on the shirt between the knot and the collar, as a tie band does. A piece keeps half its own thickness."""
        if not len(wtri):
            return {'wing_vertices': 0}
        self._collar_cache = {}
        pos = p.pos
        cx, cz = self.neck_axis(skin)
        wv = np.unique(wtri)
        comp = components(wtri, len(pos))
        clamped = under_collar = on_shirt = 0
        for k in np.unique(comp[wv]):
            vs = wv[comp[wv] == k]
            rows = {}
            for i in vs:
                x, y, z = pos[i]
                r, rs, hits, d = self.radial(cx, cz, x, y, z, under_p, skin)
                first_c = next((t for t, c in hits if c), None)
                below = [t for t, c in hits if not c and (first_c is None or t < first_c)]
                if rs is None:                          # the skin row ends just below the collar: use the neck above
                    for up in (0.004, 0.008, 0.012):
                        rs = self.radial(cx, cz, x, y + up, z, under_p, skin)[1]
                        if rs is not None:
                            break
                floor = max(below + ([rs] if rs is not None else []), default=r - NECKBAND_GAP_M)
                rows[i] = (r, floor, first_c, d)
            rmed = float(np.median([v[0] for v in rows.values()]))
            fmed = float(np.median([v[1] for v in rows.values()]))
            for i in vs:
                r, floor, first_c, d = rows[i]
                lo = floor + NECKBAND_GAP_M
                hi = (first_c - NECKBAND_GAP_M) if first_c is not None else 1.0
                nr = max(floor, fmed) + NECKBAND_GAP_M + 0.0005 + 0.5 * (r - rmed)
                if nr < lo or nr > hi:
                    nr = (lo + hi) / 2 if lo > hi else min(max(nr, lo), hi)
                    clamped += 1
                under_collar += first_c is not None
                on_shirt += first_c is None
                pos[i, 0] = cx + d[0] * nr
                pos[i, 2] = cz + d[2] * nr
        p.set_pos(pos)
        return {'wing_vertices': int(len(wv)), 'clamped': clamped, 'under_collar': int(under_collar),
                'on_shirt_visible': int(on_shirt), 'neck_axis_xz': [round(cx, 4), round(cz, 4)]}

    def seat_neckband_v(self, p, fr, under_p, skin, wtri, wing_v):
        """Pointed-collar blouse (Autumn): the knot fills the collar's V opening at its top, so a band placed round
        the neck would show nowhere. Each side's wing pieces are laid as the band: from the knot's top corner up along
        the inside of the collar point (its outer edge NECKBAND_UNDER_LEAF_M under the leaf) into the collar notch
        (the first NECKBAND_V_VISIBLE of the side's angular span), then round the neck under the collar (the rest),
        between the neck / collar stand and the collar as seat_neckband does."""
        if not len(wtri):
            return {'wing_vertices': 0}
        self._collar_cache = {}
        pos = p.pos
        cx, cz = self.neck_axis(skin)
        knot = np.array([i for i in np.unique(p.tri) if i not in wing_v and pos[i, 1] < 1.32], int)
        yk = float(pos[knot, 1].max())
        top = knot[pos[knot, 1] > yk - 0.004]
        xk = float(np.abs(pos[top, 0] - cx).max())

        def front_kind(x, y):
            h = fr.hits(x, y)
            return h, bool(h) and bool(h[0][1] or h[0][3])   # covered by a collar leaf (or only skin: closed)
        y = yk
        while y < yk + 0.04 and not front_kind(cx, y)[1]:
            y += 0.0005
        yn = y                                           # the notch: the collar closes over the centre line

        def edge(y_, side):
            for dx in np.arange(0.0, 0.05, 0.0005):
                if front_kind(cx + side * dx, y_)[1]:
                    return dx
            return 0.05
        wv = np.unique(wtri)
        ang = np.degrees(np.arctan2(pos[wv, 0] - cx, pos[wv, 2] - cz))
        ymed = float(np.median(pos[wv, 1]))
        rmed = float(np.median(np.hypot(pos[wv, 0] - cx, pos[wv, 2] - cz)))
        shown = hidden = 0
        new = {}
        for side in (-1, 1):
            sel = np.sign(ang) == side
            if not sel.any():
                continue
            a0, a1 = np.abs(ang[sel]).min(), np.abs(ang[sel]).max()
            for i, a in zip(wv[sel], np.abs(ang[sel])):
                t = (a - a0) / max(a1 - a0, 1e-6)
                off = pos[i, 1] - ymed                       # across the band (its own width)
                thick = np.hypot(pos[i, 0] - cx, pos[i, 2] - cz) - rmed
                if t <= NECKBAND_V_VISIBLE:
                    u = t / NECKBAND_V_VISIBLE
                    y_ = (yk - 0.003) + u * (yn + 0.002 - (yk - 0.003))
                    e = edge(y_, side)
                    x_ = cx + side * max(min(xk, e + NECKBAND_UNDER_LEAF_M) - NECKBAND_HALF_W - off, 0.001)
                    h, cov = front_kind(x_, y_)
                    if cov and h and h[0][1]:              # under the leaf: between it and what lies behind
                        zc = h[0][0]
                        behind = [e_[0] for e_ in h[1:] if e_[0] < zc - 0.001]
                        lo = (behind[0] + TUCK_GAP_M) if behind else zc - 0.006
                        z_ = min(max(zc - TUCK_GAP_M - 0.001 + 0.3 * thick, lo), zc - TUCK_GAP_M)
                    elif h:
                        z_ = h[0][0] + 0.0012 + max(0.0, 0.3 * thick)
                    else:
                        z_ = pos[i, 2]
                    new[i] = (x_, y_, z_)
                    shown += 1
                else:                                        # round the neck under the collar, at the notch height
                    u = (t - NECKBAND_V_VISIBLE) / (1 - NECKBAND_V_VISIBLE)
                    y_ = yn + 0.002 + off * 0.5
                    an = np.radians(side * (8.0 + u * (a1 - 8.0)))
                    d = np.array([np.sin(an), 0.0, np.cos(an)])
                    o = np.array([cx, y_, cz])
                    ts = ray_mesh(o, d, skin.pos, skin.tri)
                    rs = float(ts.max()) if len(ts) else None
                    hits = []
                    for q in under_p:
                        flag = self._collar_cache.get(id(q))
                        if flag is None:
                            flag = self._collar_cache[id(q)] = collar_flags(q.pos, q.tri, q.uv)[0]
                        for selc, is_c in ((flag, True), (~flag, False)):
                            if selc.any():
                                hits += [(float(t_), is_c) for t_ in ray_mesh(o, d, q.pos, q.tri[selc])]
                    hits = sorted(v for v in hits if rs is None or v[0] > rs + 0.0005)
                    first_c = next((t_ for t_, c in hits if c), None)
                    below = [t_ for t_, c in hits if not c and (first_c is None or t_ < first_c)]
                    floor = max(below + ([rs] if rs is not None else []), default=rmed)
                    lo = floor + NECKBAND_GAP_M
                    hi = (first_c - NECKBAND_GAP_M) if first_c is not None else lo + 0.002
                    nr = lo + 0.0005 + 0.5 * max(thick, 0.0)
                    nr = (lo + hi) / 2 if lo > hi else min(max(nr, lo), hi)
                    new[i] = (cx + d[0] * nr, y_, cz + d[2] * nr)
                    hidden += 1
        for i, v in new.items():
            pos[i] = v
        p.set_pos(pos)
        return {'wing_vertices': int(len(wv)), 'visible_strip': shown, 'round_the_neck': hidden,
                'knot_top_y': round(yk, 4), 'notch_y': round(yn, 4), 'knot_half_w': round(xk, 4),
                'neck_axis_xz': [round(cx, 4), round(cz, 4)]}

    def lift_cover(self, p, under_p, lay, wing_v):
        """Lift the covering surfaces (the vest's layered triangles, the collar leaves) over the tie wherever the
        tie runs under them or within VEST_LIFT_REACH_M of their edge, so their edge always lies on the tie."""
        pos_t = p.pos
        keep = ~np.isin(p.tri, list(wing_v)).any(1) if wing_v else np.ones(len(p.tri), bool)
        z0 = np.zeros(keep.sum(), bool)
        tf = Front([(pos_t, p.tri[keep], z0, z0)])
        out = {}
        for q in under_p:
            L = lay[id(q)] | (collar_flags(q.pos, q.tri, q.uv)[0] & ~lay[id(q)])
            if not L.any():
                continue
            vp = q.pos
            only = np.zeros(len(vp), bool)
            only[np.unique(q.tri[L])] = True
            only[np.unique(q.tri[~L])] = False         # never move a vertex the blouse / placket also uses
            cand = np.nonzero(only & (np.abs(vp[:, 0]) < 0.08) & (vp[:, 1] > 1.10) & (vp[:, 1] < 1.32))[0]
            need = np.zeros(len(vp))
            R = VEST_LIFT_REACH_M
            for i in cand:
                x, y, z = vp[i]
                zt = [tf.top(x + dx, y + dy) for dx, dy in ((0, 0), (R, 0), (-R, 0), (0, R), (0, -R))]
                zt = [v for v in zt if v is not None and v - z < VEST_LIFT_DEPTH_M]   # the front vest only
                if zt:
                    need[i] = max(0.0, max(zt) + VEST_OVER_M - z)
            src = np.nonzero(need > 0)[0]
            off = np.zeros(len(vp))
            if len(src):
                for i in np.nonzero(only)[0]:
                    dd = np.linalg.norm(vp[src] - vp[i], axis=1)
                    off[i] = (need[src] * np.exp(-(dd / VEST_LIFT_FALLOFF_M) ** 2)).max()
                off[need > 0] = np.maximum(off[need > 0], need[need > 0])
            vp[:, 2] += off
            q.set_pos(vp)
            out[q.mesh_name] = {'lifted_vertices': int((off > 1e-4).sum()), 'max_lift_m': round(float(off.max()), 4)}
        return out

    # ---------------------------------------------------------------- autumn vest surface
    def recolour(self, out_mat, st, src_mat, parts, cache):
        tex = super().recolour(out_mat, st, src_mat, parts, cache)
        if self.recipe['season'] == 'autumn' and out_mat == 'body':
            self.vest_detail(tex, st, src_mat, parts, cache)
        return tex

    def violet_maps(self, edition, vest_srgb):
        k = self.sv.k
        mat = self.sv.models[edition].materials[f'tops0{k}']
        img = self.sv.tex[edition, f'tops0{k}']
        dist = np.linalg.norm(WD.srgb_lab(img.reshape(-1, 3)).reshape(img.shape) - WD.srgb_lab(vest_srgb), axis=-1)
        m = dist < VEST_LAB_MATCH
        r = VEST_DETAIL_RADIUS * img.shape[0] // 512
        alb_ratio = local_ratio(lin(img) @ LUM, m, r)
        nrm = T.decode(WD.zt.read_file(mat.texture('NormalMap')))[0].astype(np.float64)
        ao = T.decode(WD.zt.read_file(mat.texture('AOMap')))[0][..., 0].astype(np.float64) / 255
        if ao.shape != m.shape:
            mm = WF.resize(m.astype(float), *ao.shape) > 0.5
        else:
            mm = m
        ao_ratio = local_ratio(ao, mm, VEST_DETAIL_RADIUS * ao.shape[0] // 512)
        return m, alb_ratio, nrm, ao_ratio

    def vest_detail(self, tex, st, src_mat, parts, cache):
        m = WD.material_of(self.za, st, src_mat)
        tx = {t['Name']: t['File'] for t in m['Textures']}
        lym = T.decode(WD.tex_path(self.za, st, tx['LayerMaskMap']).read_bytes())[0]
        H, W = lym.shape[:2]
        P, C, (ys, xs, fi, uvs, dist) = self._project_cached(st, src_mat, parts, cache, H, W)
        isl, n = WB.components(C)
        lay = lym[..., :3].max(-1) >= 128
        sizes = np.bincount(isl[lay & C], minlength=n + 1)
        sizes[0] = 0
        main = np.nonzero(sizes >= 0.3 * sizes.max())[0]
        sv = self.sv
        k = sv.k
        body = lay[ys, xs] & np.isin(isl[ys, xs], main) & (dist < 0.05) & (fi >= 0)
        body[fi >= 0] &= sv.FM[fi[fi >= 0]] == f'tops0{k}'
        svc = sv.sample(self.edition, np.where(body, fi, -1), uvs)
        vest_srgb = np.median(svc[body], 0)
        vm, alb_ratio, vnrm, ao_ratio = self.violet_maps(self.edition, vest_srgb)
        # only texels that land on Violet's vest colour carry its detail (not its piping, zip tape or crest patch)
        on_vest = bilinear(vm.astype(float), uvs) > 0.5
        body &= on_vest
        b = np.nonzero(body)[0]
        # albedo luminance ratio
        R = np.ones(len(ys))
        R[b] = bilinear(alb_ratio, uvs[b])
        full = np.ones((H, W))
        full[ys, xs] = R
        Ht, Wt = tex['alb'].shape[:2]
        if (Ht, Wt) != (H, W):
            full = WF.resize(full, Ht, Wt)
        tex['alb'] = np.clip(tex['alb'] * full[..., None], 0, 1)
        # normal detail: Violet tangent normal -> world (Violet frame) -> rotate onto the Z-A surface -> Z-A tangent
        fF = sv.F[fi[b]]
        fUV = sv.FUV[fi[b]]
        V = sv.V
        if not hasattr(sv, '_frames'):
            sv._frames = {}
        if k not in sv._frames:
            key = np.round(V, 5)
            _, inv = np.unique(key, axis=0, return_inverse=True)
            inv = inv.ravel()
            Nw = np.zeros((inv.max() + 1, 3))
            e1, e2 = V[sv.F[:, 1]] - V[sv.F[:, 0]], V[sv.F[:, 2]] - V[sv.F[:, 0]]
            Nf = np.cross(e1, e2)
            for c in range(3):
                np.add.at(Nw, inv[sv.F[:, c]], Nf)
            sv._frames[k] = Nw[inv]
        Nvtx = sv._frames[k]
        # barycentrics of the projected uv in the face's uv triangle
        a, bb, c = fUV[:, 0], fUV[:, 1], fUV[:, 2]
        v0, v1, v2 = bb - a, c - a, uvs[b] - a
        d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
        d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
        den = np.where(np.abs(d00 * d11 - d01 * d01) > 1e-14, d00 * d11 - d01 * d01, 1e-14)
        w1 = (d11 * d20 - d01 * d21) / den
        w2 = (d00 * d21 - d01 * d20) / den
        w0 = 1 - w1 - w2
        Nv = Nvtx[fF[:, 0]] * w0[:, None] + Nvtx[fF[:, 1]] * w1[:, None] + Nvtx[fF[:, 2]] * w2[:, None]
        P0, P1, P2 = V[fF[:, 0]], V[fF[:, 1]], V[fF[:, 2]]
        e1, e2 = P1 - P0, P2 - P0
        du1, dv1 = (fUV[:, 1] - fUV[:, 0]).T
        du2, dv2 = (fUV[:, 2] - fUV[:, 0]).T
        det = du1 * dv2 - du2 * dv1
        rr = np.where(np.abs(det) > 1e-14, 1.0 / np.where(np.abs(det) > 1e-14, det, 1), 0)
        Tv = (e1 * dv2[:, None] - e2 * dv1[:, None]) * rr[:, None]
        Bv = (e2 * du1[:, None] - e1 * du2[:, None]) * rr[:, None]
        Nv, Tv, Bv = orthonormal(Nv, Tv, Bv)
        nt = bilinear(vnrm, uvs[b])
        nx, ny = nt[:, 0] / 127.5 - 1, nt[:, 1] / 127.5 - 1
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        nw = nx[:, None] * Tv + ny[:, None] * Bv + nz[:, None] * Nv
        # Z-A frames per texel (rasterised per-vertex frames of the parts of this material)
        Nz, Tz, Bz = (np.zeros((H, W, 3)) for _ in range(3))
        for q in parts:
            fn, ft, fb_ = frames(q.pos, q.uv, q.tri)
            for img, attr in ((Nz, fn), (Tz, ft), (Bz, fb_)):
                A_, Cq = WD.rasterise(attr, q.uv, q.tri, H, W)
                img[Cq] = A_[Cq]
        Nz_, Tz_, Bz_ = orthonormal(Nz[ys[b], xs[b]], Tz[ys[b], xs[b]], Bz[ys[b], xs[b]])
        # outward check: both normals should agree with the surface's own outward direction on the front torso
        flip_v = np.sign(np.median((Nv * Nz_).sum(1))) or 1.0
        nw = rotate_min(nw * flip_v, Nv * flip_v, Nz_)
        tx_, ty_, tz_ = (nw * Tz_).sum(1), (nw * Bz_).sum(1), (nw * Nz_).sum(1)
        det_n = np.zeros((H, W, 3))
        det_n[..., 2] = 1.0
        det_n[ys[b], xs[b]] = np.stack([tx_ * VEST_NORMAL_GAIN, ty_ * VEST_NORMAL_GAIN, np.maximum(tz_, 0.2)], 1)
        ao_m = np.ones((H, W))
        ao_m[ys[b], xs[b]] = bilinear(ao_ratio, uvs[b])
        mask = np.zeros((H, W), bool)
        mask[ys[b], xs[b]] = True
        self.vest_aux = {'st': st, 'normal': det_n, 'ao': ao_m, 'mask': mask}
        self.r['vest_detail'] = {
            'violet_vest_srgb': [int(c) for c in vest_srgb], 'texels': int(len(b)),
            'violet_texels_matched': int(vm.sum()), 'normal_frame_flip': float(flip_v),
            'albedo_ratio_p5_p50_p95': [round(float(q), 3) for q in np.percentile(R[b], [5, 50, 95])],
            'ao_ratio_p5_p50_p95': [round(float(q), 3) for q in np.percentile(ao_m[mask], [5, 50, 95])],
            'normal_tilt_deg_p50_p95': [round(float(q), 1) for q in np.percentile(np.degrees(np.arccos(np.clip(tz_, -1, 1))), [50, 95])]}

    def atlas(self, plan, texs):
        files, bm = super().atlas(plan, texs)
        aux = getattr(self, 'vest_aux', None)
        if aux is not None:
            self.vest_aux_into_atlas(files, bm, plan, aux)
        return files, bm

    def vest_aux_into_atlas(self, files, bm, plan, aux):
        AW, AH = self.atlas_size
        r = self.rects['body']
        Hs, Ws = r['src']
        x0, y0, x1, y1 = r['box']
        ax, ay = r['at']
        nrm = aux['normal']
        if nrm.shape[:2] != (Hs, Ws):
            nrm = WF.resize(nrm, Hs, Ws)
        nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-9)
        ao = WF.resize(aux['ao'], Hs, Ws) if aux['ao'].shape != (Hs, Ws) else aux['ao']
        mk = (WF.resize(aux['mask'].astype(float), Hs, Ws) > 0.5) if aux['mask'].shape != (Hs, Ws) else aux['mask']
        cn = np.zeros((AH, AW, 3))
        cn[..., 2] = 1
        ca = np.ones((AH, AW))
        cm = np.zeros((AH, AW), bool)
        cn[ay:ay + r['h'], ax:ax + r['w']] = nrm[y0:y1, x0:x1]
        ca[ay:ay + r['h'], ax:ax + r['w']] = ao[y0:y1, x0:x1]
        cm[ay:ay + r['h'], ax:ax + r['w']] = mk[y0:y1, x0:x1]
        btx = {t['Name']: t['File'] for t in bm['Textures']}
        body_st = plan['body'][0]
        stats = {}
        for name in ('NormalMap', 'OcclusionMap'):
            path = self.dest_dir / files[name]
            img = T.decode(path.read_bytes())[0].astype(np.float64)
            h, w = img.shape[:2]
            m_ = cm if (h, w) == (AH, AW) else WF.resize(cm.astype(float), h, w) > 0.5
            if name == 'NormalMap':
                det = cn if (h, w) == (AH, AW) else WF.resize(cn, h, w)
                sx, sy = img[..., 0] / 127.5 - 1, img[..., 1] / 127.5 - 1
                sz = np.sqrt(np.clip(1 - sx * sx - sy * sy, 0, 1))
                ox, oy, oz = sx + det[..., 0], sy + det[..., 1], sz * det[..., 2]      # whiteout blend
                ln = np.maximum(np.sqrt(ox * ox + oy * oy + oz * oz), 1e-9)
                img[..., 0] = np.where(m_, (ox / ln + 1) * 127.5, img[..., 0])
                img[..., 1] = np.where(m_, (oy / ln + 1) * 127.5, img[..., 1])
            else:
                a_ = ca if (h, w) == (AH, AW) else WF.resize(ca, h, w)
                for c in range(3):
                    img[..., c] = np.where(m_, img[..., c] * a_, img[..., c])
            tmpl = WD.tex_path(self.za, body_st, btx[name]).read_bytes()
            path.write_bytes(T.encode_resized(np.clip(np.round(img), 0, 255).astype(np.uint8), tmpl))
            stats[name] = int(m_.sum())
        self.r.setdefault('vest_detail', {})['atlas_texels'] = stats

    # ---------------------------------------------------------------- checks
    def posed_check(self):
        super().posed_check()
        if self.recipe['season'] not in TIE_SEASONS or not getattr(self, 'tie_classes', None):
            return
        parts, skin = self.lods['']
        tie = [p for p in parts if p.out_mat == 'necktie'][0]
        under_p = [p for p in parts if not (p.rule or '').startswith('overlay')]
        ibp = PO.rest_world(str(self.za))[0]
        rw = lambda q: (q.vb[:, 36:40].astype(np.int64), q.vb[:, 40:48].copy().view('<u2').reshape(-1, 4) / 65535.0)  # noqa: E731
        flags = [collar_flags(q.pos, q.tri, q.uv)[0] for q in under_p]
        lays = [self.layered(q) for q in under_p]
        ids = np.array(sorted(self.tie_classes))
        kinds = [self.tie_classes[i] for i in ids]
        wv = np.array(sorted(getattr(self, 'wing_vertices', set())), int)
        cx, cz = self.neck_axis(skin)
        res = {}
        for name, ang in PO.POSES.items():
            mats = PO.pose_mats(str(self.za), ang)
            tp = PO.skin(tie.pos, *rw(tie), ibp, mats)[ids]
            meshes = [(PO.skin(q.pos, *rw(q), ibp, mats), q.tri, f & ~L, L) for q, f, L in zip(under_p, flags, lays)]
            z = np.zeros(len(skin.tri), bool)
            meshes.append((PO.skin(skin.pos, *rw(skin), ibp, mats), skin.tri, z, z, True))
            fr = Front(meshes)
            behind = shown = 0
            min_open = np.inf
            for q, k in zip(tp, kinds):
                h = fr.hits(q[0], q[1])
                if not h:
                    continue
                if k in ('open', 'neck'):
                    g = q[2] - h[0][0]
                    min_open = min(min_open, g)
                    behind += g < 0
                elif k in ('tuck', 'under'):
                    shown += q[2] > h[0][0]
            # neckband: on its ray from the neck axis each wing vertex must lie outside the skin / shirt and
            # inside the first collar surface
            class _M:
                pass
            posed = []
            self._collar_cache = {}
            for (gpos, gtri, f, L), q in zip(meshes[:-1], under_p):
                m_ = _M()
                m_.pos, m_.tri, m_.uv = gpos, gtri, q.uv
                self._collar_cache[id(m_)] = f
                posed.append(m_)
            sk = _M()
            sk.pos, sk.tri = meshes[-1][0], skin.tri
            wp = PO.skin(tie.pos, *rw(tie), ibp, mats)[wv] if len(wv) else np.zeros((0, 3))
            inside = outside = 0
            for q in wp:
                r, rs, hits, _ = self.radial(cx, cz, q[0], q[1], q[2], posed, sk)
                first_c = next((t for t, c in hits if c), None)
                below = [t for t, c in hits if not c and (first_c is None or t < first_c)] + ([rs] if rs else [])
                inside += bool(below) and r < max(below)
                outside += first_c is not None and r > first_c
            res[name] = {'open_behind_garment': int(behind), 'hidden_showing': int(shown),
                         'min_open_clearance_m': round(float(min_open), 4) if np.isfinite(min_open) else None,
                         'neckband_inside_shirt_or_neck': int(inside), 'neckband_through_collar': int(outside),
                         'neckband_vertices': int(len(wv))}
        res.update({k: kinds.count(k) for k in ('open', 'tuck', 'under', 'neck', 'free')})
        self.r['tie_seat_posed'] = res


def main(job_path):
    job = json.loads(Path(job_path).read_text(encoding='utf-8'))
    out = Path(job['out'])
    out.mkdir(parents=True, exist_ok=True)
    report = {}
    cur = {}
    for body in job.get('bodies', ['p1', 'p2']):
        caches = {}
        for o in job['outfits']:
            season = WD.RECIPES[o['recipe']]['season']
            key = (body, season)
            if key not in cur:
                cur.clear()
                cur[key] = WH.Violet(job['sv_root'], body, season)
            cache = caches.setdefault((season, o['recipe']), {})
            Outfit(job, body, o['recipe'], o['edition'], o['slot'], cur[key], report).run(cache)
            print(body, o, 'done', flush=True)
    (out / 'report.json').write_text(json.dumps(report, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)), encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1])
