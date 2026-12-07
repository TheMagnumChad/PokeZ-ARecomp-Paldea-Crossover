"""W10G (Blender, private): W10F uniforms with the w10d-*-03 review fixes.

blender -b --factory-startup --python W10G_build.py -- <job.json>

Fixes over W10F (academy-uniform-10/11, runs w10d-uva-03 / naranja-03):
  * Crest position and layering, as on Violet. The badge is drawn on the garment layer under Violet's crest spot
    (Spring: the shirt, under the strap; Winter: the jacket front, under the lapel; Summer: the left sleeve;
    Autumn: the vest). It is never drawn on the strap, a buckle or the lapel, so those cover part of it in game,
    as Violet's strap and lapel cover its crest. The anchor is the spot near Violet's crest centre where the
    visible share of the badge matches the share that shows on Violet (both measured with rays from the badge
    surface). W10F instead required the whole badge on one UV panel with nothing in front, which walked it
    9-12 cm to the shoulder/upper sleeve on Spring, Winter and Summer.
  * Violet's crest is a separate decal patch (grey/olive/gold) floating on the garment. The texel projection hit
    that patch, and a small Z-A island under it took the patch colour as a painted 4th colour (Spring: the grey/gold
    square on the chest; Autumn: dark green trim). The crest-patch faces are removed from the projection BVH.
  * Autumn vest trim: every layered vest island except the two body panels (V band, neck band, armhole and hem
    ribs, the small V-tip piece) takes Violet's vest piping colour: Uva = the vest yellow, Naranja = near-black.
    The V-tip piece had projected onto Violet's tie, which made the purple/orange fragment under the V.
  * Autumn tie: the four neckband wings of the Blazer tie (they wrap the neck under the Blazer collar) poke through
    the blouse collar, so they are dropped. The blade is no longer cut at the V in coarse triangle rows (which left
    a stepped edge). It runs 2.5 cm under the vest between blouse and vest, and the cut sits there, hidden.
  * Summer: the double-breasted buttons of Z-A's Vest & Ribbon Blouse front are removed (albedo, normal, AO,
    specular in-painted), for a plain front like Violet's shirt.
  * Palette shade rows: a uniform cell's shade colour is the cell colour times the stock shade ratio as one
    scalar (luminance). W10F used the per-channel stock ratio of a red stock cell, so the Uva Winter white shirt
    shaded pink.
"""
import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W10F_build as WF  # noqa: E402  (also applies W10F's recipe changes to W10D)
import W10D_build as WD  # noqa: E402
import W10D_pose as PO  # noqa: E402
import W10C_build as WB  # noqa: E402
import W10C_tex as T  # noqa: E402

lin, srgb, fb, fb_write = WD.lin, WD.srgb, WD.fb, WD.fb_write
CELLS = WD.CELLS
LUM = np.array([0.2126, 0.7152, 0.0722])
# Violet vest piping (hem band of the autumn tops albedo, 512 px): Uva = vest yellow, Naranja = near-black
WD.SAMPLE[2]['trim'] = (160, 300, 350, 345)
CREST_SEARCH_M = 0.09                  # candidate anchors within this distance of Violet's crest centre
VISIBLE_COST_M = 0.15                  # cost of a visible-share mismatch vs Violet, metres per 100 %
MIN_VISIBLE = 0.3                      # a badge showing less than this is never chosen when another fits
TIE_UNDER_M = 0.025                    # autumn tie blade kept this far under the vest V (hidden cut)


def inpaint(img, mask, iters=400):
    """Fill masked texels of an H x W x C float image from their unmasked neighbours (diffusion)."""
    out = img.copy()
    known = ~mask
    todo = mask.copy()
    for _ in range(iters):
        if not todo.any():
            break
        acc = np.zeros_like(out)
        cnt = np.zeros(mask.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            k = np.roll(np.roll(known, dy, 0), dx, 1)
            acc += np.roll(np.roll(out, dy, 0), dx, 1) * k[..., None]
            cnt += k
        new = todo & (cnt > 0)
        out[new] = acc[new] / cnt[new][:, None]
        known |= new
        todo &= ~new
    soft = WB.dilate(mask, 1)                       # a few smoothing passes over the filled area
    for _ in range(4):
        blur = (np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1) + out) / 5
        out[soft] = blur[soft]
    return out


class Violet(WD.Violet):
    """Violet design source without its crest decal faces in the projection BVH."""

    def __init__(self, sv_root, body, season):
        super().__init__(sv_root, body, season)
        x0, y0, x1, y1, _ = WD.CREST[self.k]
        mat = f'tops0{self.k}'
        th, tw = self.tex['uva', mat].shape[:2]
        s = tw / 512
        cen = self.FUV.mean(1) * [tw, th]
        decal = (self.FM == mat) & (cen[:, 0] > x0 * s) & (cen[:, 0] < x1 * s) & (cen[:, 1] > y0 * s) & (cen[:, 1] < y1 * s)
        self.decal_faces = int(decal.sum())
        self.F, self.FUV, self.FM = self.F[~decal], self.FUV[~decal], self.FM[~decal]
        self.bvh = BVHTree.FromPolygons([Vector(v) for v in self.V], self.F.tolist(), all_triangles=True)

    def crest(self, edition, size_hint=0.0001):
        """W10D crest, without pieces of Violet's tie that fall inside the crest box (autumn: the tie tip sits
        just above the badge, and its triangles were drawn into the badge as a purple/orange sliver)."""
        x0, y0, x1, y1, _ = WD.CREST[self.k]
        mat = f'tops0{self.k}'
        img = self.tex[edition, mat]
        th, tw = img.shape[:2]
        sx = tw / 512
        x0, y0, x1, y1 = x0 * sx, y0 * sx, x1 * sx, y1 * sx
        tie = WD.srgb_lab(self.sample_rect(edition, 'tie'))
        model = self.models[edition]
        real = model.submeshes
        subs, dropped = [], 0
        for s in real:
            if s.material != mat:
                subs.append(s)
                continue
            t = np.asarray(s.indices).reshape(-1, 3)
            uv = s.attrs['TEXCOORD_0'].astype(np.float64)
            cen = uv[t].mean(1) * [tw, th]
            box = (cen[:, 0] > x0) & (cen[:, 0] < x1) & (cen[:, 1] > y0) & (cen[:, 1] < y1)
            bt = np.nonzero(box)[0]
            # connected pieces of the in-box triangles (shared vertices); a piece in the tie colour is the tie
            par = {}

            def root(a):
                while par.setdefault(a, a) != a:
                    par[a] = par[par[a]]
                    a = par[a]
                return a
            for i in bt:
                a, b, c = (int(v) for v in t[i])
                for u_, v_ in ((a, b), (b, c)):
                    ru, rv = root(u_), root(v_)
                    if ru != rv:
                        par[ru] = rv
            lab = np.array([root(int(t[i, 0])) for i in bt]) if len(bt) else np.array([])
            drop = np.zeros(len(t), bool)
            for k in np.unique(lab):
                sel = bt[lab == k]
                px = np.clip(cen[sel].astype(int), 0, [tw - 1, th - 1])
                col = np.median(img[px[:, 1], px[:, 0]], 0)
                if np.linalg.norm(WD.srgb_lab(col) - tie) < 25:
                    drop[sel] = True
            dropped += int(drop.sum())
            subs.append(type('Sub', (), {'material': s.material, 'attrs': s.attrs,
                                         'indices': t[~drop].ravel()})())
        model.submeshes = subs
        try:
            cr = super().crest(edition, size_hint)
        finally:
            model.submeshes = real
        cr['tie_triangles_dropped'] = dropped
        return cr

    def crest_visible(self, cr, U, V):
        """Share of Violet's badge that its own garment pieces (strap, lapel, tie) do not cover."""
        c, n = cr['c'], cr['n']
        radial = c - np.array([0.0, c[1], 0.0])
        out = n * (1.0 if radial @ n >= 0 else -1.0)
        vis = 0
        for u, v in zip(U, V):
            q = c + u * cr['e1'] + v * cr['e2']
            loc, _, _, _ = self.bvh.find_nearest(Vector(q))
            start = q + out * 0.0005
            if loc is not None and (np.array(loc) - q) @ out > 0:      # garment bulges past the decal plane
                start = np.array(loc) + out * 0.0015
            vis += self.bvh.ray_cast(Vector(start), Vector(out), 0.05)[0] is None
        return vis / len(U)


class _Proxy:
    """Violet source with overridden samples (per projected texel) and sample rectangles."""

    def __init__(self, real, colours=None, rects=None):
        self._real, self._colours, self._rects = real, colours, rects or {}

    def __getattr__(self, k):
        return getattr(self._real, k)

    def sample(self, edition, fi, uvs):
        out = self._real.sample(edition, fi, uvs)
        if self._colours is not None:
            idx, col = self._colours
            out[idx] = col
        return out

    def sample_rect(self, edition, what):
        if what in self._rects:
            return self._rects[what]
        return self._real.sample_rect(edition, what)


class Outfit(WF.Outfit):
    # ---------------------------------------------------------------- geometry: summer buttons
    def apply_rules(self):
        super().apply_rules()
        if self.recipe['season'] != 'summer':
            return
        for lod, (parts, _) in self.lods.items():
            for p in parts:
                if p.rule != 'drop_ribbon':
                    continue
                pos = p.pos
                par = np.arange(len(pos))

                def root(a):
                    while par[a] != a:
                        par[a] = par[par[a]]
                        a = par[a]
                    return a
                for a, b, c in p.tri:
                    for x, y in ((a, b), (b, c)):
                        ra, rb = root(x), root(y)
                        if ra != rb:
                            par[ra] = rb
                tc = np.array([root(int(i)) for i in p.tri[:, 0]])
                drop = np.zeros(len(p.tri), bool)
                found = []
                for k in np.unique(tc):
                    s_ = tc == k
                    v = np.unique(p.tri[s_])
                    c = pos[v].mean(0)
                    ext = np.ptp(pos[v], 0)
                    # the double-breasted vest buttons: small separate pieces on the front below the chest
                    if s_.sum() <= 80 and ext[0] < 0.025 and ext[1] < 0.025 and c[2] > 0.05                             and 0.95 < c[1] < 1.15 and 0.025 < abs(c[0]) < 0.07:
                        drop |= s_
                        found.append([round(float(t), 3) for t in c])
                p.tri = p.tri[~drop]
                self.r.setdefault('button_pieces_dropped', {})[f'{p.mesh_name}{lod}'] = len(found)

    # ---------------------------------------------------------------- geometry: autumn tie
    def overlay(self):
        if self.recipe['season'] != 'autumn':
            return super().overlay()
        info = {}
        for lod, (parts, skin) in self.lods.items():
            under_p = [p for p in parts if not (p.rule or '').startswith('overlay')]
            for p in parts:
                if p.rule != 'overlay_under':
                    continue
                info[f'{p.mesh_name}{lod}'] = self.tie_under_vest(p, under_p, skin, lod)
        self.r['overlay'] = info

    def tie_under_vest(self, p, under_p, skin, lod):
        pos = p.pos
        # 1. neckband wings: separate components above the knot, off the centre line
        par = np.arange(len(pos))

        def root(a):
            while par[a] != a:
                par[a] = par[par[a]]
                a = par[a]
            return a
        for a, b, c in p.tri:
            for x, y in ((a, b), (b, c)):
                ra, rb = root(x), root(y)
                if ra != rb:
                    par[ra] = rb
        comp = np.array([root(i) for i in range(len(pos))])
        tcomp = comp[p.tri[:, 0]]
        wings = []
        for k in np.unique(tcomp):
            v = np.unique(p.tri[tcomp == k])
            if pos[v, 1].min() > 1.275 and abs(pos[v, 0].mean()) > 0.01 and len(v) < 30:
                wings.append(int(k))
        p.tri = p.tri[~np.isin(tcomp, wings)]
        # 2. vest (stock-layered) and blouse (unlayered) triangles of the garment under the tie
        vest_t, blouse_t = [], []
        for q in under_p:
            if q.src != 'vest':
                continue
            m = WD.material_of(self.za, WD.stem(self.body, q.src) + WF.MATFILE.get(q.src, ''), q.material)
            tx = {t['Name']: t['File'] for t in m['Textures']}
            lym = T.decode(WD.tex_path(self.za, WD.stem(self.body, q.src), tx['LayerMaskMap']).read_bytes())[0]
            H, W = lym.shape[:2]
            c = q.uv[q.tri].mean(1)
            L = lym[np.clip((c[:, 1] * H).astype(int), 0, H - 1), np.clip((c[:, 0] * W).astype(int), 0, W - 1)]
            lay = L[:, :3].max(1) >= 128
            vest_t.append(BVHTree.FromPolygons([Vector(v) for v in q.pos], q.tri[lay].tolist(), all_triangles=True))
            blouse_t.append(BVHTree.FromPolygons([Vector(v) for v in q.pos], q.tri[~lay].tolist(), all_triangles=True))

        def front_z(trees, x, y, z0):
            best = None
            for tr in trees:
                hit = tr.ray_cast(Vector((x, y, z0 + 0.08)), Vector((0, 0, -1)), 0.2)
                if hit[0] is not None and (best is None or hit[0].z > best):
                    best = hit[0].z
            return best
        used = np.unique(p.tri)
        # covered = seen from the front, the vest's front surface lies in front of the blouse at this point (the
        # V opening shows the blouse; the rib band folds inward there, so a forward ray alone over-reports)
        covered = np.zeros(len(pos), bool)
        for i in used:
            x, y, z = pos[i]
            if y > 1.25:
                continue
            zv = front_z(vest_t, x, y, z)
            zb = front_z(blouse_t, x, y, z)
            covered[i] = zv is not None and (zb is None or zv > zb + 0.0005)
        # 3. hidden cut: keep the blade TIE_UNDER_M below the highest covered centre-line vertex (V tip)
        cx = np.median(pos[used, 0])
        centre = covered & (np.abs(pos[:, 0] - cx) < 0.006)
        ytop = pos[centre, 1].max() if centre.any() else None
        trimmed = 0
        if ytop is not None:
            keep = pos[p.tri, 1].max(1) >= ytop - TIE_UNDER_M
            trimmed = int((~keep).sum())
            p.tri = p.tri[keep]
        used = np.unique(p.tri)
        # 4. visible part: clearance push as W10D (blouse, vest, skin), smoothed
        trees = [BVHTree.FromPolygons([Vector(v) for v in q.pos], q.tri.tolist(), all_triangles=True) for q in under_p + [skin]]
        need = np.zeros(len(pos))
        for i in used:
            if covered[i]:
                continue
            v = Vector(pos[i])
            for tr in trees:
                loc, nrm, _, _ = tr.find_nearest(v)
                if loc is None:
                    continue
                d = (v - loc).dot(nrm)
                if (v - loc).length < 0.03 and d < WD.TIE_CLEARANCE:
                    need[i] = max(need[i], WD.TIE_CLEARANCE - d)
        off = np.zeros(len(pos))
        vis = used[~covered[used]]
        for i in vis:
            dd = np.linalg.norm(pos[vis] - pos[i], axis=1)
            off[i] = (need[vis] * np.exp(-(dd / 0.012) ** 2)).max()
        pos[:, 2] += off
        # the blouse curls forward at the bottom of the V (z +8 mm over 1 cm): keep the visible blade 3 mm in front
        # of the blouse just below each vertex too, or the triangle down to the next row dips behind it
        lifted = 0
        for i in vis:
            x, y, z = pos[i]
            zs = [front_z(blouse_t, x, y - dy, z) for dy in (0.0, 0.004, 0.008, 0.012)]
            zs = [v for v in zs if v is not None]
            if zs and z < max(zs) + 0.003:
                pos[i, 2] = max(zs) + 0.003
                lifted += 1
        # 5. hidden part: 4-7 mm behind the vest front (in front of the blouse where there is one); the Z-A blouse
        # has no surface under the vest below the V, so the blade hugs the vest instead of sinking into the body
        squeezed, tight = 0, 0
        for i in used[covered[used]]:
            x, y, z = pos[i]
            zv = front_z(vest_t, x, y, z)
            zb = front_z(blouse_t, x, y, z)
            if zv is None:
                continue
            # at the V notch the blouse curls forward just above the tucked row: stay in front of that curl too,
            # or the triangle up to the last visible row dips behind the blouse
            above = [front_z(blouse_t, x, y + dy, z) for dy in (0.004, 0.008, 0.012)]
            above = [v for v in above if v is not None]
            lo = max((zb + 0.001) if zb is not None else -1.0, zv - 0.007, (max(above) + 0.001) if above else -1.0)
            hi = zv - 0.002
            if hi < lo:
                pos[i, 2] = (zv + (zb if zb is not None else zv - 0.004)) / 2
                tight += 1
            else:
                pos[i, 2] = min(max(z, lo), hi)
            squeezed += 1
        p.set_pos(pos)
        if lod == '':
            self.tie_hidden = {int(i) for i in used[covered[used]]}
        return {'wing_components_dropped': len(wings), 'trimmed_triangles': trimmed,
                'cut_below_v_m': TIE_UNDER_M, 'v_tip_y': None if ytop is None else round(float(ytop), 4),
                'hidden_vertices': squeezed, 'hidden_tight_gap': tight, 'lifted_over_blouse': lifted,
                'max_push_m': round(float(off.max()), 4), 'pushed_vertices': int((off > 1e-4).sum())}

    # ---------------------------------------------------------------- colours
    def _project_cached(self, st, src_mat, parts, cache, H, W):
        key = (st, src_mat, tuple(sorted(p.mesh_name for p in parts)), tuple(len(p.tri) for p in parts))
        if key not in cache:
            P = np.zeros((H, W, 3))
            C = np.zeros((H, W), bool)
            for p in parts:
                Pp, Cp = WD.rasterise(p.pos, p.uv, p.tri, H, W)
                P[Cp] = Pp[Cp]
                C |= Cp
            cache[key] = (P, C, self.sv.project(P, C))
        return cache[key]

    def recolour(self, out_mat, st, src_mat, parts, cache):
        if self.recipe['season'] == 'autumn' and out_mat == 'body':
            tex = self.recolour_vest(out_mat, st, src_mat, parts, cache)
        else:
            tex = super().recolour(out_mat, st, src_mat, parts, cache)
        if self.recipe['season'] == 'summer' and out_mat == 'body':
            self.plain_front(tex)
        return tex

    def recolour_vest(self, out_mat, st, src_mat, parts, cache):
        """Autumn: the vest's trim islands take Violet's vest piping colour."""
        m = WD.material_of(self.za, st, src_mat)
        tx = {t['Name']: t['File'] for t in m['Textures']}
        lym = T.decode(WD.tex_path(self.za, st, tx['LayerMaskMap']).read_bytes())[0]
        H, W = lym.shape[:2]
        P, C, (ys, xs, fi, uvs, dist) = self._project_cached(st, src_mat, parts, cache, H, W)
        isl, n = WB.components(C)
        lay = lym[..., :3].max(-1) >= 128
        sizes = np.bincount(isl[lay & C], minlength=n + 1)
        sizes[0] = 0
        main = set(np.nonzero(sizes >= 0.3 * sizes.max())[0].tolist())
        it = isl[ys, xs]
        trim = lay[ys, xs] & ~np.isin(it, list(main))
        # the knit vest's small unlayered tab at the V notch: W10D paints colourless tabs with the projected
        # Violet colour, which there is Violet's tie (the purple/orange fragment under the V in -03)
        Pt = P[ys, xs]
        unl = ~lay[ys, xs]
        unl_img = C & ~lay                                # unlayered pieces sized as W10D sizes them
        ulab, un = WB.components(unl_img)
        usz = np.bincount(ulab.ravel(), minlength=un + 1)
        usz[0] = 1 << 30
        notch = unl & (usz[ulab[ys, xs]] < 1500) & (np.abs(Pt[:, 0]) < 0.04) & (Pt[:, 1] > 1.10) & (Pt[:, 1] < 1.24) & (Pt[:, 2] > 0.03)
        trim |= notch
        colour = self.sv.sample_rect(self.edition, 'trim')
        real = self.sv
        self.sv = _Proxy(real, colours=(np.nonzero(trim)[0], colour), rects={'collar': None})
        try:
            tex = super().recolour(out_mat, st, src_mat, parts, cache)
        finally:
            self.sv = real
        self.r['vest_trim'] = {'violet_srgb': [int(v) for v in colour], 'texels': int(trim.sum()), 'notch_texels': int(notch.sum()),
                               'islands': int(len(np.unique(it[trim]))), 'body_panels': len(main)}
        return tex

    def plain_front(self, tex):
        """Summer: remove the double-breasted buttons of the Z-A vest front (round dark albedo spots)."""
        alb, C, P = tex['alb'], tex['C'], tex['P']
        L = alb @ LUM
        k = 10
        num = np.zeros_like(L)
        den = np.zeros_like(L)
        Lc = np.where(C, L, 0.0)
        for dy in range(-k, k + 1, 2):
            for dx in range(-k, k + 1, 2):
                num += np.roll(np.roll(Lc, dy, 0), dx, 1)
                den += np.roll(np.roll(C.astype(float), dy, 0), dx, 1)
        local = num / np.maximum(den, 1)
        dark = C & (L < 0.82 * local)
        lab, n = WB.components(dark)
        mask = np.zeros(C.shape, bool)
        found = []
        for i in range(1, n + 1):
            s = lab == i
            cnt = int(s.sum())
            if not 20 <= cnt <= 1500:
                continue
            yy, xx = np.nonzero(s)
            h, w = yy.ptp() + 1, xx.ptp() + 1
            q = P[s].mean(0)
            if not (0.33 <= h / w <= 3.0 and cnt / (h * w) > 0.5):
                continue                                  # not round
            if not (q[2] > 0.03 and 0.9 < q[1] < 1.25 and abs(q[0]) < 0.13):
                continue                                  # front torso only
            mask |= s
            found.append([round(float(v), 3) for v in q])
        mask = WB.dilate(mask, 2) & C
        tex['alb'] = inpaint(alb, mask)
        tex['flatten'] = mask
        self.r['plain_front'] = {'buttons': len(found), 'texels': int(mask.sum()), 'button_centres_m': found}

    # ---------------------------------------------------------------- crest
    def crest(self, tex):
        cr = dict(self.sv.crest(self.edition))
        c_v = cr['c']
        H2, W2 = tex['H'] * 2, tex['W'] * 2
        parts = self.lods[''][0]
        P = np.zeros((H2, W2, 3))
        C = np.zeros((H2, W2), bool)
        PI = np.full((H2, W2), -1)
        for pi, p in enumerate(parts):
            if p.out_mat != WD.CREST_ON[self.recipe['season']]:
                continue
            Pp, Cp = WD.rasterise(p.pos, p.uv, p.tri, H2, W2)
            P[Cp] = Pp[Cp]
            C |= Cp
            PI[Cp] = pi
        trees = {pi: BVHTree.FromPolygons([Vector(v) for v in p.pos], p.tri.tolist(), all_triangles=True)
                 for pi, p in enumerate(parts) if len(p.tri)}
        gx = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) / 2
        gy = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) / 2
        nrm = np.cross(gx, gy)
        nrm /= np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-12)
        half0 = 0.5 * max(cr['width_m'], cr['height_m'])
        why = {'facing': 0, 'off_surface': 0, 'not_cloth': 0, 'over_layer': 0}
        # badge sample points (plane u, v) where the Violet badge is opaque
        E, S = cr['E'], cr['S']
        ry_, rx_ = np.nonzero(cr['alpha'] > 0.5)
        k = np.linspace(0, len(rx_) - 1, min(90, len(rx_))).astype(int)
        U = (rx_[k] + 0.5) / S * 2 * E - E
        V = E - (ry_[k] + 0.5) / S * 2 * E
        # Violet: the share of its badge that shows past its own strap / lapel / tie
        f_v = self.sv.crest_visible(cr, U, V)

        def basis(n0):
            e1 = np.cross([0.0, 1.0, 0.0], n0)
            e1 /= max(np.linalg.norm(e1), 1e-9)
            return e1, np.cross(n0, e1)

        lym1 = tex['lym']
        H1, W1 = lym1.shape[:2]

        def layered(pi, face):
            q = parts[pi]
            c = q.uv[q.tri[face]].mean(0)
            return lym1[min(int(c[1] * H1), H1 - 1), min(int(c[0] * W1), W1 - 1), :3].max() > 0

        view = np.array([0.0, 0.0, np.sign(cr['n'][2]) or 1.0]) if abs(cr['n'][2]) > 0.5 else cr['n']

        def over_layer(c0, out_n, pi):
            """Another panel of the same garment lies 5-20 mm under this point: it is a lapel or flap (the Z-A
            blazer front is 9-13 mm under its lapel; that panel is stock-unlayered). Cloth thickness and lining
            (<= 4 mm) do not count; face normals do not help (the lapel's winding is reversed). Only used where
            Violet's own badge is partly covered (Spring strap, Winter lapel)."""
            if f_v > 0.95:          # nothing covers Violet's badge (Summer sleeve, Autumn vest): no layer rule
                return False
            # along the view direction of Violet's badge (front): a surface normal would run sideways on the
            # lapel's rolled edge, or in under the lapel from a slanted side-chest
            dirn = -view
            o = Vector(c0 + dirn * 0.001)
            for _ in range(6):
                loc, nn, face, dist = trees[pi].ray_cast(o, Vector(dirn), 0.02)
                if loc is None:
                    return False
                depth = (Vector(c0) - loc).length
                if depth > 0.02:
                    return False
                if depth > 0.005:
                    return True
                o = loc + Vector(dirn) * 0.0005
            return False

        # Spring / Winter (Violet's badge partly covered): the badge is projected from the front (view direction)
        # onto the under-layer, and its visible share is measured from the front, as the game camera sees it
        layered_mode = f_v <= 0.95

        def under(q, pi):
            """Point of the under-layer seen along the view through q: the first surface, or the panel 5-25 mm
            behind it when the first one is a lapel/flap over it."""
            o = Vector(q + view * 0.15)
            hits = []
            for _ in range(8):
                loc, nn, face, dist = trees[pi].ray_cast(o, Vector(-view), 0.3)
                if loc is None:
                    break
                hits.append((np.array(loc), nn))
                o = loc - Vector(view) * 0.0005
            if not hits:
                return None
            first = hits[0][0]
            for h, nn in hits[1:]:
                gap = (first - h) @ view
                if 0.005 < gap < 0.025:
                    return h
                if gap >= 0.025:
                    break
            return first

        def visible_front(c0, pi):
            e1, e2 = basis(view)
            vis = off = other = 0
            for u, v in zip(U, V):
                q = c0 + u * e1 + v * e2
                loc = under(q, pi)
                if loc is None or abs((loc - c0) @ view) > 0.06:
                    off += 1
                    continue
                o = Vector(loc + view * 0.001)
                hits = [pj for pj, tr in trees.items() if tr.ray_cast(o, Vector(view), 0.05)[0] is not None]
                if not hits:
                    vis += 1
                elif any(pj != pi for pj in hits):
                    other += 1
            if off > 0.03 * len(U):
                return None
            n_on = max(len(U) - off, 1)
            return vis / n_on, other / n_on

        def visible(c0, n0, out_n, pi):
            """(share of the badge that shows, share under another part such as the tie) for a badge drawn on
            this part's surface under c0. Only the garment's own outer layer (strap, lapel) may cover it, as on
            Violet. None when more than 3 % of it falls off the under-layer (onto a lapel, past the garment
            edge, neck or armhole)."""
            e1, e2 = basis(n0)
            vis = off = other = 0
            for u, v in zip(U, V):
                q = c0 + u * e1 + v * e2
                loc, nn, _, dd = trees[pi].find_nearest(Vector(q))
                if loc is None or dd > 0.02 or abs(Vector(nn).dot(Vector(n0))) < 0.2:
                    off += 1
                    continue
                if over_layer(np.array(loc), out_n, pi):      # this part of the badge would sit on the lapel
                    off += 1
                    continue
                o = Vector(loc) + Vector(out_n) * 0.001
                hits = [pj for pj, tr in trees.items() if tr.ray_cast(o, Vector(out_n), 0.05)[0] is not None]
                if not hits:
                    vis += 1
                elif any(pj != pi for pj in hits):
                    other += 1
            if off > 0.03 * len(U):
                return None
            n_on = max(len(U) - off, 1)
            return vis / n_on, other / n_on

        region = C & (np.linalg.norm(P - c_v, axis=-1) < CREST_SEARCH_M)
        ys, xs = np.nonzero(region)
        d = np.linalg.norm(P[ys, xs] - c_v, axis=1)
        order = np.argsort(d)
        order = order[::max(1, len(order) // 3000)]
        best = None
        evals = []
        for j in order:
            if best is not None and d[j] >= best[0]:
                break
            y, x = ys[j], xs[j]
            c0 = P[y, x]
            n0 = nrm[y, x] * (np.sign(nrm[y, x] @ cr['n']) or 1.0)
            if n0 @ cr['n'] < 0.35:
                why['facing'] += 1
                continue
            radial = c0 - np.array([0.0, c0[1], 0.0])
            out_n = n0 * (1.0 if radial @ n0 >= 0 else -1.0)
            # the badge goes on cloth (not a strap) and on the under-layer: not on a lapel or flap that lies over
            # another layered panel of the same garment (Violet's crest sits under its lapel / strap)
            if not tex['lym'][y // 2, x // 2, :3].max():
                why['not_cloth'] += 1
                continue
            if over_layer(c0, out_n, PI[y, x]):
                why['over_layer'] += 1
                continue
            res = visible_front(c0, PI[y, x]) if layered_mode else visible(c0, n0, out_n, PI[y, x])
            if res is None:
                why['off_surface'] += 1
                continue
            f, other = res
            cost = d[j] + VISIBLE_COST_M * abs(f - f_v) + (1.0 if f < MIN_VISIBLE else 0.0) + (1.0 if other > 0.02 else 0.0)
            evals.append((round(float(cost), 4), [round(float(v), 4) for v in c0], round(f, 3), round(other, 3)))
            if best is None or cost < best[0]:
                best = (cost, j, n0, f)
        fallback = best is None
        if fallback:
            j = order[0]
            best = (d[j], j, nrm[ys[j], xs[j]] * (np.sign(nrm[ys[j], xs[j]] @ cr['n']) or 1.0), None)
        _, j, n0, f_za = best
        s = 1.0
        c_za = P[ys[j], xs[j]]
        pi = PI[ys[j], xs[j]]
        r = half0
        if layered_mode:
            # front projection onto the under-layer: every texel of the anchor's part inside the badge's front
            # silhouette, except lapel/flap texels (they lie over it and cover part of the badge, as on Violet)
            n_draw = view
            e1, e2 = basis(view)
            rel = P - c_za
            depth = rel @ view
            lateral = np.linalg.norm(rel - depth[..., None] * view, axis=-1)
            sel = C & (PI == pi) & (lateral < r * 1.5 + 0.004) & (depth > -0.06) & (depth < 0.03)
            sel &= np.abs(nrm @ view) > 0.15
            sel &= np.repeat(np.repeat(tex['lym'][..., :3].max(-1) > 0, 2, 0), 2, 1)
            for yy_, xx_ in zip(*np.nonzero(sel)):
                if over_layer(P[yy_, xx_], view, pi):
                    sel[yy_, xx_] = False
        else:
            # draw on the anchor's own surface only (across UV seams), never on A-only pieces
            n_draw = n0
            e1, e2 = basis(n0)
            depth = (P - c_za) @ n0
            sel = C & (PI == pi) & (np.linalg.norm(P - c_za, axis=-1) < r * 1.5 + 0.004)
            sel &= (depth > -0.03) & (depth < 0.004) & (np.abs(nrm @ n0) > 0.3)
            sel &= np.repeat(np.repeat(tex['lym'][..., :3].max(-1) > 0, 2, 0), 2, 1)
        ys2, xs2 = np.nonzero(sel)
        E, S = cr['E'], cr['S']
        subs = [(-0.375 + 0.25 * i, -0.375 + 0.25 * k) for i in range(4) for k in range(4)]
        okx = (C[ys2, (xs2 + 1) % W2] & C[ys2, xs2 - 1]).astype(float)
        oky = (C[(ys2 + 1) % H2, xs2] & C[ys2 - 1, xs2]).astype(float)
        acc_a = np.zeros(len(ys2))
        acc_c = np.zeros((len(ys2), 3))
        for dx, dy in subs:
            q = P[ys2, xs2] + gx[ys2, xs2] * (dx * okx)[:, None] + gy[ys2, xs2] * (dy * oky)[:, None] - c_za
            u, v = (q @ e1) / s, (q @ e2) / s
            rx = (u + E) / (2 * E) * S - 0.5
            ry = (E - v) / (2 * E) * S - 0.5
            inside = (rx >= 0) & (ry >= 0) & (rx < S - 1) & (ry < S - 1)
            rxi, ryi = np.clip(rx.astype(int), 0, S - 1), np.clip(ry.astype(int), 0, S - 1)
            al = cr['alpha'][ryi, rxi] * inside
            acc_a += al
            acc_c += cr['rgb'][ryi, rxi] * al[:, None]
        a = acc_a / len(subs)
        hit = acc_a > 0
        col = np.zeros((len(ys2), 3))
        col[hit] = acc_c[hit] / acc_a[hit][:, None]
        albl = WB.upsample2(tex['alb'])
        lym2 = np.repeat(np.repeat(tex['lym'], 2, 0), 2, 1)
        m = a > 0.004
        yy, xx, aa = ys2[m], xs2[m], a[m][:, None]
        albl[yy, xx] = albl[yy, xx] * (1 - aa) + lin(col[m]) * aa
        for ch in range(3):
            lym2[yy, xx, ch] = (lym2[yy, xx, ch] * (1 - aa[:, 0])).astype(np.uint8)
        tex['alb'], tex['lym'], tex['H'], tex['W'] = albl, lym2, H2, W2
        tex['scale'] = 2
        if 'flatten' in tex:
            tex['flatten'] = np.repeat(np.repeat(tex['flatten'], 2, 0), 2, 1)
        self.r['crest_anchor'] = {'shift_from_violet_m': round(float(np.linalg.norm(c_za - c_v)), 4),
                                  'shift_xyz_m': [round(float(v), 4) for v in c_za - c_v],
                                  'visible_share_violet': round(float(f_v), 3),
                                  'visible_share_za': None if f_za is None else round(float(f_za), 3),
                                  'fallback_nearest': fallback, 'rejected': why,
                                  'projection': 'front view, under-layer' if layered_mode else 'surface normal',
                                  'best_candidates': sorted(evals)[:6],
                                  'violet_decal_faces_excluded': getattr(self.sv, 'decal_faces', None)}
        self.r['crest'] = {'violet_center_m': [round(float(v), 4) for v in c_v], 'za_center_m': [round(float(v), 4) for v in c_za],
                           'width_m': round(cr['width_m'] * s, 4), 'height_m': round(cr['height_m'] * s, 4),
                           'texels_2x': int((a > 0.5).sum()),
                           'violet_tie_triangles_dropped': cr.get('tie_triangles_dropped')}

    # ---------------------------------------------------------------- atlas (W10F + scalar shade + flatten)
    def atlas(self, plan, texs):
        flat = {k: t.pop('flatten') for k, t in texs.items() if 'flatten' in t}
        files, bm = super().atlas(plan, texs)
        # palette shade rows: one scalar (luminance) shade ratio per cell
        pal_path = self.dest_dir / files['ColorTableMap']
        pal = T.decode(pal_path.read_bytes())[0].copy()
        fixed = []
        for k, info in enumerate(self.r['palette_layers']):
            i = CELLS[k] - 1
            top = lin(pal[0:2, i * 2:i * 2 + 2, :3].reshape(-1, 3).mean(0))
            sh = lin(pal[2:4, i * 2:i * 2 + 2, :3].reshape(-1, 3).mean(0))
            ratio = float(np.clip((sh @ LUM) / max(top @ LUM, 1e-4), 0.2, 1.0))
            new = srgb(np.clip(top * ratio, 0, 1))
            pal[2:4, i * 2:i * 2 + 2, :3] = new
            info['shade_srgb'] = new.tolist()
            fixed.append(ratio)
        pal_b = (Path(self.za) / Path(plan['body'][0]).parent /
                 {t['Name']: t['File'] for t in bm['Textures']}['ColorTableMap']).read_bytes()
        pal_path.write_bytes(T.encode_into(pal, pal_b))
        self.r['shade_ratio'] = [round(v, 3) for v in fixed]
        if flat:
            self.flatten_aux(files, bm, plan, flat)
        return files, bm

    def flatten_aux(self, files, bm, plan, flat):
        """In-paint the flattened texels (summer buttons) in the atlas normal/AO/specular maps."""
        AW, AH = self.atlas_size
        btx = {t['Name']: t['File'] for t in bm['Textures']}
        body_st = plan['body'][0]
        mask = np.zeros((AH, AW), bool)
        for out_mat, mk in flat.items():
            r = self.rects[out_mat]
            Hs, Ws = r['src']
            mk = WF.resize(mk.astype(float), Hs, Ws) > 0.25
            x0, y0, x1, y1 = r['box']
            ax, ay = r['at']
            mask[ay:ay + r['h'], ax:ax + r['w']] |= mk[y0:y1, x0:x1]
        for name in ('NormalMap', 'OcclusionMap', 'SpecularMaskMap'):
            path = self.dest_dir / files[name]
            img = T.decode(path.read_bytes())[0].astype(np.float64)
            h, w = img.shape[:2]
            mm = WF.resize(mask.astype(float), h, w) > 0.25 if (h, w) != (AH, AW) else mask
            img = inpaint(img, WB.dilate(mm, 1))
            tmpl = WD.tex_path(self.za, body_st, btx[name]).read_bytes()
            path.write_bytes(T.encode_resized(np.clip(np.round(img), 0, 255).astype(np.uint8), tmpl))
        self.r['flattened_atlas_texels'] = int(mask.sum())

    # ---------------------------------------------------------------- checks
    def posed_check(self):
        super().posed_check()
        hidden = getattr(self, 'tie_hidden', None)
        if not hidden:
            return
        parts, _ = self.lods['']
        tie = [p for p in parts if p.out_mat == 'necktie'][0]
        vest = [p for p in parts if p.src == 'vest'][0]
        ibp = PO.rest_world(str(self.za))[0]
        rw = lambda q: (q.vb[:, 36:40].astype(np.int64), q.vb[:, 40:48].copy().view('<u2').reshape(-1, 4) / 65535.0)  # noqa: E731
        hv = np.array(sorted(i for i in hidden if i in set(np.unique(tie.tri).tolist())))
        res = {}
        for name, ang in PO.POSES.items():
            mats = PO.pose_mats(str(self.za), ang)
            tp = PO.skin(tie.pos, *rw(tie), ibp, mats)[hv]
            vp = PO.skin(vest.pos, *rw(vest), ibp, mats)
            dz = []
            tr = BVHTree.FromPolygons([Vector(v) for v in vp], vest.tri.tolist(), all_triangles=True)
            for q in tp:                    # the hidden blade must stay behind the front-most vest/blouse surface
                hit = tr.ray_cast(Vector(q) + Vector((0, 0, 0.08)), Vector((0, 0, -1)), 0.2)
                if hit[0] is not None:
                    dz.append(hit[0].z - q[2])
            dz = np.array(dz) if dz else np.array([np.nan])
            res[name] = {'hidden_vertices': int(len(hv)), 'poking_out': int(np.nansum(dz < 0)),
                         'min_depth_behind_front_m': round(float(np.nanmin(dz)), 4)}
        self.r['tie_hidden_posed'] = res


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
                cur[key] = Violet(job['sv_root'], body, season)
            cache = caches.setdefault((season, o['recipe']), {})
            Outfit(job, body, o['recipe'], o['edition'], o['slot'], cur[key], report).run(cache)
            print(body, o, 'done', flush=True)
    (out / 'report.json').write_text(json.dumps(report, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)), encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1])
