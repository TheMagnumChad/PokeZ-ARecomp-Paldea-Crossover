"""W10F (Blender, private): Academy uniforms as ONE clothing material, like every stock Z-A outfit.

blender -b --factory-startup --python W10F_build.py -- <job.json>

Why (w10d-uva-02 / naranja-02): every stock Z-A garment has exactly one clothing material ('body', 'tops' or
'bottoms') plus 'upperbody_skin', each mesh with one part. W10D wrote one mesh with 3-4 parts and 3-4 clothing
materials (body / bottoms / necktie / collar). The game did not draw those parts with their own materials in the
slots that carry a cloth skeleton (Spring, Summer: Suspender .trskl; Winter: Blazer .trskl): the Chino trousers and
shorts and the Winter tie came out in the body material's colours. Only Autumn (no skeleton) drew every part with
its own material. W10F removes the dependency: all garment pieces are packed into one texture atlas and drawn
by a single 'body' material (+ the stock 'upperbody_skin'), one mesh with one part, exactly the stock layout.

Colours still go through the Z-A palette: the per-piece Violet colours from W10D's projection are merged into at
most three uniform layer cells (R, G, B -> 29, 30, 31; A off) and the albedo of each piece is rescaled so
cell x albedo keeps the projected colour; a fourth+ colour is painted into the albedo (A-only, as straps).

Also W10F:
  * Summer: Z-A's Vest & Ribbon Blouse (upb0007) is the base: a real round collar and short puff sleeves with
    their own arm skin row. The ribbon is dropped (the uniform tie replaces it); the vest panel takes the Violet
    shirt colour (it is the outer torso shell, there is no blouse under it).
  * Autumn: the knit vest uses its stock tex_00 material (plain knit albedo); the 'normal' albedo carries the
    argyle diamonds that showed in w10d-uva-02 f05420.
  * Crest: anchored on the nearest texel where the whole badge fits on one panel, in the patch plane and not
    under another surface (Winter: it sat on the lapel edge).
"""
import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W10D_build as WD  # noqa: E402
import W10C_build as WB  # noqa: E402
import W10C_tex as T  # noqa: E402

lin, srgb, fb, fb_write = WD.lin, WD.srgb, WD.fb, WD.fb_write
CELLS = WD.CELLS
LAYER_SCALES = WD.LAYER_SCALES

WD.SRC['ribbon'] = 'upb0007_00_ribbon'
# stock material file per source (suffix of the .trmtr): the knit vest's tex_00 set is the plain knit
MATFILE = {'vest': '_00'}
WD.RECIPES['summer'] = dict(season='summer', skin=('ribbon', 'upb_skin_mesh_shape'), skel=None,
                            parts=[('ribbon', 'upb_tops_mesh_shape', 'body', 'drop_ribbon'),
                                   ('shorts', 'lwb_pants_mesh_shape', 'bottoms', None),
                                   ('blazer', 'upb_necktie_mesh_shape', 'necktie', 'overlay')])
# Winter: the shirt under the open Z-A blazer is its own piece in the Violet collar/shirt colour (W10D projected the
# closed Violet jacket onto it, so the shirt front read as the jacket colour)
WD.RECIPES['winter'] = dict(season='winter', skin=('blazer', 'upb_upperbodyskin_mesh_shape'), skel='blazer',
                            parts=[('blazer', 'upb_jacket_mesh_shape', 'body', None),
                                   ('blazer', 'upb_shirt_mesh_shape', 'shirt', None),
                                   ('blazer', 'upb_necktie_mesh_shape', 'necktie', None),
                                   ('chino', 'lwb_pants_mesh_shape', 'bottoms', None)])
SAME_COLOUR_LAB = 14.0     # pieces whose projected Violet colours are this close share one palette layer
# crest target shift (m) from the Violet crest centre: Violet's winter jacket is closed, so its crest sits where the Z-A
# blazer has its open lapel (w10d-uva-02 f06000: badge against the lapel edge). On the open blazer the badge goes
# on the left breast panel, outboard of the lapel
CREST_SHIFT = {'winter': (0.035, -0.012, 0.0)}


def resize(a, h, w):
    """Bilinear resize of an H x W x C (or H x W) array to h x w (texel centres)."""
    squeeze = a.ndim == 2
    if squeeze:
        a = a[..., None]
    H, W = a.shape[:2]
    if (H, W) == (h, w):
        out = a.astype(np.float64)
    else:
        ys = np.clip((np.arange(h) + 0.5) * H / h - 0.5, 0, H - 1)
        xs = np.clip((np.arange(w) + 0.5) * W / w - 0.5, 0, W - 1)
        y0, x0 = np.floor(ys).astype(int), np.floor(xs).astype(int)
        y1, x1 = np.minimum(y0 + 1, H - 1), np.minimum(x0 + 1, W - 1)
        fy, fx = (ys - y0)[:, None, None], (xs - x0)[None, :, None]
        a = a.astype(np.float64)
        out = (a[y0][:, x0] * (1 - fy) * (1 - fx) + a[y0][:, x1] * (1 - fy) * fx
               + a[y1][:, x0] * fy * (1 - fx) + a[y1][:, x1] * fy * fx)
    return out[..., 0] if squeeze else out


class Outfit(WD.Outfit):
    # ---- geometry rules
    def load(self):
        super().load()
        for src, mesh, mat, rule in self.recipe['parts']:
            if rule == 'drop_ribbon':
                st = WD.stem(self.body, src)
                m = WD.material_of(self.za, st, 'tops')
                tx = {t['Name']: t['File'] for t in m['Textures']}
                lym = T.decode(WD.tex_path(self.za, st, tx['LayerMaskMap']).read_bytes())[0]
                alb = T.decode(WD.tex_path(self.za, st, tx['BaseColorMap']).read_bytes())[0]
                self.masks[src] = (lym, alb)

    def apply_rules(self):
        super().apply_rules()
        for lod, (parts, skin) in self.lods.items():
            for p in parts:
                if p.rule != 'drop_ribbon':
                    continue
                lym, _ = self.masks[p.src]
                H, W = lym.shape[:2]
                c = p.uv[p.tri].mean(1)
                L = lym[np.clip((c[:, 1] * H).astype(int), 0, H - 1), np.clip((c[:, 0] * W).astype(int), 0, W - 1)].astype(int)
                cen = p.pos[p.tri].mean(1)
                ribbon = L[:, 1] > 127                                   # stock layer G = the ribbon bow
                ring = (L[:, :4].max(1) < 128) & (cen[:, 1] > 1.18) & (np.abs(cen[:, 0]) < 0.06) & (cen[:, 2] > 0)
                drop = ribbon | ring
                p.tri = p.tri[~drop]
                self.r.setdefault('dropped_triangles', {})[f'{p.mesh_name}{lod}'] = int(drop.sum())

    def recolour(self, out_mat, st, src_mat, parts, cache):
        if out_mat != 'shirt':
            return super().recolour(out_mat, st, src_mat, parts, cache)
        real, colour = self.sv, self.sv.sample_rect(self.edition, 'collar')

        class Plain:                       # the shirt takes one Violet colour (the collar's), like the tie
            project = staticmethod(real.project)
            sample_rect = staticmethod(real.sample_rect)

            @staticmethod
            def sample(edition, fi, uvs):
                return np.tile(colour, (len(fi), 1))
        self.sv = Plain
        try:
            return super().recolour(out_mat, st, src_mat, parts, cache)
        finally:
            self.sv = real

    def materials_plan(self):
        plan = {}
        for out_mat, (st, src_mat, parts) in super().materials_plan().items():
            suffix = MATFILE.get(parts[0].src, '')
            plan[out_mat] = (st + suffix, src_mat, parts)
        return plan

    # ---- crest: the whole badge on one panel, in the patch plane, not under another surface
    def crest(self, tex):
        cr = dict(self.sv.crest(self.edition))
        cr['violet_c'] = cr['c']
        shift = np.array(CREST_SHIFT.get(self.recipe['season'], (0.0, 0.0, 0.0)))
        cr['c'] = cr['c'] + shift * [np.sign(cr['c'][0]) or 1.0, 1.0, 1.0]
        H2, W2 = tex['H'] * 2, tex['W'] * 2
        parts = self.lods[''][0]
        P = np.zeros((H2, W2, 3))
        C = np.zeros((H2, W2), bool)
        PI = np.full((H2, W2), -1)                       # texel -> part index (same-layer overlay test)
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
        region = C & (np.linalg.norm(P - cr['c'], axis=-1) < 0.17)     # search area (components are slow)
        lab, _ = WB.components(region)
        ys, xs = np.nonzero(region)
        d = np.linalg.norm(P[ys, xs] - cr['c'], axis=1)
        half = 0.5 * max(cr['width_m'], cr['height_m']) * 1.15
        order = np.argsort(d)
        order = order[d[order] < 0.12] if (d < 0.12).any() else order[:1]
        chosen, tried = None, 0
        why = {'facing': 0, 'panel': 0, 'covered': 0, 'fold': 0}
        step = max(1, len(order) // 300)
        for j in order[::step]:
            y, x = ys[j], xs[j]
            c0 = P[y, x]
            n0 = nrm[y, x] * np.sign(nrm[y, x] @ cr['n'] or 1.0)
            if n0 @ cr['n'] < 0.8:
                why['facing'] += 1
                continue
            tried += 1
            radial = c0 - np.array([0.0, c0[1], 0.0])
            out_n = cr['n'] * (1.0 if radial @ cr['n'] >= 0 else -1.0)     # outward patch normal
            # the badge disc on this part's surface: same part, facing the same way, close to the patch plane
            facing = np.abs(nrm[ys, xs] @ n0) > 0.7
            disc = (np.linalg.norm(P[ys, xs] - c0, axis=1) < half) & (PI[ys, xs] == PI[y, x]) & facing
            near = disc & (np.abs((P[ys, xs] - c0) @ cr['n']) < 0.012)
            same = near & (lab[ys, xs] == lab[y, x])
            # the badge disc must be one panel (no UV seam / other panel inside it)
            if same.sum() < 0.92 * near.sum() or near.sum() < 0.6 * disc.sum():
                why['panel'] += 1
                continue
            # nothing in front of the badge or a 1 cm margin around it (tie, strap, lapel)
            ring = np.linalg.norm(P[ys, xs] - c0, axis=1) < half + 0.010
            ring &= (np.abs((P[ys, xs] - c0) @ cr['n']) < 0.02) & (PI[ys, xs] == PI[y, x]) & facing
            k = np.nonzero(ring)[0][::max(1, int(ring.sum()) // 60)]
            blocked = 0
            for i in k:
                q = P[ys[i], xs[i]]
                o = Vector(q + out_n * 0.0015)
                for tr in trees.values():
                    if tr.ray_cast(o, Vector(out_n), 0.04)[0] is not None:
                        blocked += 1
                        why['covered'] += 1
                        break
                if blocked:
                    break
            if blocked:
                continue
            chosen = j
            break
        fallback = chosen is None
        if fallback:
            chosen = order[0]
        self.r['crest_anchor'] = {'shift_from_violet_m': round(float(d[chosen]), 4), 'candidates_tried': tried,
                                  'fallback_nearest': fallback, 'rejected': why}
        # draw the badge around the chosen anchor (W10D math, anchor replaced)
        c_za = P[ys[chosen], xs[chosen]]
        near = (lab == lab[ys[chosen], xs[chosen]])
        e1, e2, E, S = cr['e1'], cr['e2'], cr['E'], cr['S']
        subs = [(-0.375 + 0.25 * i, -0.375 + 0.25 * k) for i in range(4) for k in range(4)]
        ys2, xs2 = np.nonzero(near)
        okx = (C[ys2, (xs2 + 1) % W2] & C[ys2, xs2 - 1]).astype(float)
        oky = (C[(ys2 + 1) % H2, xs2] & C[ys2 - 1, xs2]).astype(float)
        plane = np.abs((P[ys2, xs2] - c_za) @ cr['n']) < 0.012
        acc_a = np.zeros(len(ys2))
        acc_c = np.zeros((len(ys2), 3))
        for dx, dy in subs:
            p = P[ys2, xs2] + gx[ys2, xs2] * (dx * okx)[:, None] + gy[ys2, xs2] * (dy * oky)[:, None] - c_za
            u, v = p @ e1, p @ e2
            rx = (u + E) / (2 * E) * S - 0.5
            ry = (E - v) / (2 * E) * S - 0.5
            inside = (rx >= 0) & (ry >= 0) & (rx < S - 1) & (ry < S - 1) & plane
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
        sel = a > 0.004
        yy, xx, aa = ys2[sel], xs2[sel], a[sel][:, None]
        albl[yy, xx] = albl[yy, xx] * (1 - aa) + lin(col[sel]) * aa
        for ch in range(3):
            lym2[yy, xx, ch] = (lym2[yy, xx, ch] * (1 - aa[:, 0])).astype(np.uint8)
        tex['alb'], tex['lym'], tex['H'], tex['W'] = albl, lym2, H2, W2
        tex['scale'] = 2
        self.r['crest'] = {'violet_center_m': [round(float(v), 4) for v in cr['violet_c']], 'target_shift_m': shift.tolist(),
                           'za_center_m': [round(float(v), 4) for v in c_za],
                           'width_m': round(cr['width_m'], 4), 'height_m': round(cr['height_m'], 4),
                           'texels_2x': int((a > 0.5).sum())}

    # ---- the atlas: one material for every garment piece
    def atlas(self, plan, texs):
        groups = {}                 # source material file -> [out_mat]
        for out_mat, (st, src_mat, _) in plan.items():
            groups.setdefault((st, src_mat), []).append(out_mat)
        # source rectangle (aux texels) per group: the whole texture, or the UV box of a tie-only group
        rects = []
        for (st, src_mat), mats in groups.items():
            m = WD.material_of(self.za, st, src_mat)
            tx = {t['Name']: t['File'] for t in m['Textures']}
            Hs, Ws = T.decode(WD.tex_path(self.za, st, tx['NormalMap']).read_bytes())[0].shape[:2]
            box = (0, 0, Ws, Hs)
            if mats == ['necktie']:
                uv = np.concatenate([p.uv[np.unique(p.tri)] for lod in self.lods.values() for p in lod[0]
                                     if p.out_mat == 'necktie' and len(p.tri)])
                x0, y0 = np.floor(uv.min(0) * [Ws, Hs]).astype(int) - 16
                x1, y1 = np.ceil(uv.max(0) * [Ws, Hs]).astype(int) + 16
                x0, y0 = max(0, x0 // 32 * 32), max(0, y0 // 32 * 32)
                x1, y1 = min(Ws, -(-x1 // 32) * 32), min(Hs, -(-y1 // 32) * 32)
                box = (x0, y0, x1, y1)
            rects.append(dict(key=(st, src_mat), mats=mats, m=m, tx=tx, src=(Hs, Ws), box=box,
                              w=box[2] - box[0], h=box[3] - box[1]))
        # shelf-pack into a power-of-two atlas (aux resolution; albedo and mask at 2x)
        rects.sort(key=lambda r: (-(r['w'] * r['h']), r['mats'] != ['body']))
        AW = max(1024, max(r['w'] for r in rects))
        occ = []
        for r in rects:
            y = 0
            while True:
                placed = False
                for x in range(0, AW - r['w'] + 1, 32):
                    if all(x + r['w'] <= ox or ox + ow <= x or y + r['h'] <= oy or oy + oh <= y for ox, oy, ow, oh in occ):
                        r['at'] = (x, y)
                        occ.append((x, y, r['w'], r['h']))
                        placed = True
                        break
                if placed:
                    break
                y += 32
        AH = 1 << int(np.ceil(np.log2(max(oy + oh for ox, oy, ow, oh in occ))))
        AH = max(AH, 512)
        self.r['atlas'] = {'size_aux': [AW, AH], 'rects': [{'source': f'{Path(r["key"][0]).name}:{r["key"][1]}', 'materials': r['mats'],
                                                             'at': list(r['at']), 'box': list(r['box'])} for r in rects]}
        # global layer cells: merge per-piece layer colours (Violet targets) into <= 3 palette layers
        regions = []                # (out_mat, channel, cell_lin, shade_lin, target_srgb, texels)
        for out_mat, tex in texs.items():
            info = self.r['materials'][out_mat]['layers']
            for L in info:
                ch = 'RGB'.index(L['channel'])
                i = CELLS[ch] - 1
                cell = lin(tex['pal'][0:2, i * 2:i * 2 + 2, :3].reshape(-1, 3).mean(0))
                shade = lin(tex['pal'][2:4, i * 2:i * 2 + 2, :3].reshape(-1, 3).mean(0))
                regions.append(dict(mat=out_mat, ch=ch, cell=cell, shade=shade, target=np.array(L['violet_srgb'], float),
                                    texels=L['texels']))
        regions.sort(key=lambda g: -g['texels'])
        clusters = []
        for g in regions:
            lab = WD.srgb_lab(g['target'])
            best = None
            for k, c in enumerate(clusters):
                dist = np.linalg.norm(lab - c['lab'])
                if dist < SAME_COLOUR_LAB and (best is None or dist < best[1]):
                    best = (k, dist)
            if best is None and len(clusters) < 3:
                clusters.append(dict(lab=lab, members=[g]))
                g['k'] = len(clusters) - 1
            elif best is not None:
                clusters[best[0]]['members'].append(g)
                g['k'] = best[0]
            else:
                g['k'] = None                     # painted into the albedo
        pal = texs['body']['pal'].copy()
        gcells = []
        for k, c in enumerate(clusters):
            G = np.max([g['cell'] for g in c['members']], 0)
            G = np.maximum(G, 1e-3)
            lead = c['members'][0]
            shade = np.clip(lead['shade'] * G / np.maximum(lead['cell'], 1e-4), 0, 1)
            i = CELLS[k] - 1
            pal[0:2, i * 2:i * 2 + 2, :3] = srgb(G)
            pal[2:4, i * 2:i * 2 + 2, :3] = srgb(shade)
            c['G'] = G
            gcells.append({'channel': 'RGB'[k], 'cell': CELLS[k], 'cell_srgb': srgb(G).tolist(),
                           'pieces': [[g['mat'], 'RGB'[g['ch']], [int(v) for v in g['target']]] for g in c['members']]})
        for k in range(len(clusters), 3):                   # unused layers: white
            i = CELLS[k] - 1
            pal[:, i * 2:i * 2 + 2, :3] = 255
        i = CELLS[3] - 1
        pal[0:2, i * 2:i * 2 + 2, :3] = 255
        self.r['palette_layers'] = gcells
        self.r['painted_pieces'] = [[g['mat'], 'RGB'[g['ch']], [int(v) for v in g['target']]] for g in regions if g['k'] is None]
        # compose the atlases at the stock texel density (aux resolution). The crest material was drawn at 2x
        # (supersampled badge) and is box-filtered back to 1x here: stock Z-A prints sit at this density, and a 2x
        # albedo for the whole atlas would push the stage past its byte budget
        alb = np.zeros((AH, AW, 3))
        lym = np.zeros((AH, AW, 4), np.uint8)
        aux = {k: np.zeros((AH, AW, 4)) for k in ('NormalMap', 'OcclusionMap', 'SpecularMaskMap')}
        rim = np.zeros((AH // 4, AW // 4, 4))
        aux['NormalMap'][..., :] = [0.5, 0.5, 1.0, 1.0]

        def half(a):
            return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4

        for r in rects:
            st = r['key'][0]
            Hs, Ws = r['src']
            x0, y0, x1, y1 = r['box']
            ax, ay = r['at']
            for name in aux:
                img = T.decode(WD.tex_path(self.za, st, r['tx'][name]).read_bytes())[0].astype(np.float64) / 255
                img = resize(img, Hs, Ws)[y0:y1, x0:x1]
                aux[name][ay:ay + r['h'], ax:ax + r['w']] = img
            img = T.decode(WD.tex_path(self.za, st, r['tx']['RimLightMaskMap']).read_bytes())[0].astype(np.float64) / 255
            img = resize(img, Hs // 4, Ws // 4)[y0 // 4:y1 // 4, x0 // 4:x1 // 4]
            rim[ay // 4:ay // 4 + img.shape[0], ax // 4:ax // 4 + img.shape[1]] = img
            # our albedo / mask per piece of this source. Pass 0 writes each piece with its 6-texel gutter (the
            # first piece fills the whole box: stable texels under mips), pass 1 the exact coverage, so a gutter
            # never overwrites another piece of the same source
            pieces = []
            for out_mat in r['mats']:
                tex = texs[out_mat]
                a = tex['alb'].astype(np.float64)
                L = tex['lym'].astype(np.float64)
                if tex.get('scale', 1) == 2:
                    a, L = half(a), half(L)
                cov = WB.dilate(tex['C'], 6)
                core = tex['C']
                if a.shape[:2] != (Hs, Ws):
                    a = resize(a, Hs, Ws)
                if L.shape[:2] != (Hs, Ws):
                    L = resize(L, Hs, Ws)
                    cov = resize(cov.astype(float), Hs, Ws) > 0.5
                    core = resize(core.astype(float), Hs, Ws) > 0.5
                newL = np.zeros(L.shape, np.float64)
                for g in regions:
                    if g['mat'] != out_mat:
                        continue
                    w = (L[..., g['ch']] / 255)[..., None]
                    if g['k'] is None:              # paint: albedo carries the colour, no layer
                        a = a * (1 - w) + a * g['cell'] * w
                    else:
                        ratio = np.clip(g['cell'] / clusters[g['k']]['G'], 0, 1)
                        a = a * (1 - w) + a * ratio * w
                        newL[..., g['k']] = np.maximum(newL[..., g['k']], L[..., g['ch']])
                pieces.append((a, np.round(newL).astype(np.uint8), cov, core))
            sl = (slice(y0, y1), slice(x0, x1))
            dst = (slice(ay, ay + r['h']), slice(ax, ax + r['w']))
            da, dl = alb[dst], lym[dst]
            da[...] = pieces[0][0][sl]
            for a, newL, cov, core in pieces:
                cv = cov[sl]
                da[cv] = a[sl][cv]
                dl[cv] = newL[sl][cv]
            for a, newL, cov, core in pieces:
                cv = core[sl]
                da[cv] = a[sl][cv]
                dl[cv] = newL[sl][cv]
        alb8 = np.concatenate([srgb(alb), np.full((AH, AW, 1), 255)], -1).astype(np.uint8)
        body_st, body_src = plan['body'][0], plan['body'][1]
        bm = WD.material_of(self.za, body_st, body_src)
        btx = {t['Name']: t['File'] for t in bm['Textures']}
        tmpl = {k: WD.tex_path(self.za, body_st, btx[k]).read_bytes() for k in
                ('BaseColorMap', 'LayerMaskMap', 'NormalMap', 'OcclusionMap', 'SpecularMaskMap', 'RimLightMaskMap')}
        pal_b = (Path(self.za) / Path(body_st).parent / btx['ColorTableMap']).read_bytes()
        name = Path(self.dest).name
        files = {}
        out = {
            'BaseColorMap': ('alb', T.encode_resized(alb8, tmpl['BaseColorMap'])),
            'LayerMaskMap': ('lym', T.encode_resized(lym, tmpl['LayerMaskMap'])),
            'ColorTableMap': ('pal', T.encode_into(pal, pal_b)),
            'NormalMap': ('nrm', T.encode_resized(np.round(aux['NormalMap'] * 255).astype(np.uint8), tmpl['NormalMap'])),
            'OcclusionMap': ('ao', T.encode_resized(np.round(aux['OcclusionMap'] * 255).astype(np.uint8), tmpl['OcclusionMap'])),
            'SpecularMaskMap': ('spm', T.encode_resized(np.round(aux['SpecularMaskMap'] * 255).astype(np.uint8), tmpl['SpecularMaskMap'])),
            'RimLightMaskMap': ('rim', T.encode_resized(np.round(rim * 255).astype(np.uint8), tmpl['RimLightMaskMap'])),
        }
        for k, (short, raw) in out.items():
            fn = f'{name}_{self.tag}uni_{short}.bntx'
            (self.dest_dir / fn).write_bytes(raw)
            files[k] = fn
        T.png(alb8, self.out / f'{self.body}_{self.slot}_atlas_alb.png')
        lv = lym.copy()
        lv[..., 3] = 255
        T.png(lv, self.out / f'{self.body}_{self.slot}_atlas_lym.png')
        self.rects = {m: r for r in rects for m in r['mats']}
        self.atlas_size = (AW, AH)
        return files, bm

    def materials_one(self, files, bm):
        m = json.loads(json.dumps(bm))
        m['Name'] = 'body'
        folder = Path(self.plan_body_st).parent.name
        for t in m['Textures']:
            if t['Name'] in files:
                t['File'] = files[t['Name']]
            elif '/' not in t['File']:
                t['File'] = f'../{folder}/{t["File"]}'
        ints = {p['Name']: p for p in m['IntParams']}
        for i, c in enumerate(CELLS, 1):
            if f'BaseColorIndex{i}' in ints:
                ints[f'BaseColorIndex{i}']['Value'] = c
            else:
                m['IntParams'].append({'Name': f'BaseColorIndex{i}', 'Value': c})
        fl = {p['Name']: p for p in m.setdefault('FloatParams', [])}
        for i, s in zip((1, 2, 3, 4), LAYER_SCALES):
            if f'LayerMaskScale{i}' in fl:
                fl[f'LayerMaskScale{i}']['Value'] = s
            else:
                m['FloatParams'].append({'Name': f'LayerMaskScale{i}', 'Value': s})
        self.r['layer_scales'] = {'body': [next(p.get('Value', 0.0) for p in m['FloatParams'] if p['Name'] == f'LayerMaskScale{i}')
                                           for i in (1, 2, 3, 4)]}
        sst = WD.stem(self.body, self.recipe['skin'][0])
        sk = json.loads(json.dumps(WD.material_of(self.za, sst, 'upperbody_skin')))
        for t in sk['Textures']:
            if '/' not in t['File']:
                t['File'] = f'../{Path(sst).parent.name}/{t["File"]}'
        base = fb(self.za / (WD.slot_stem(self.body, self.slot) + '.trmtr'))
        base['Materials'] = [sk, m]
        names = [Path(self.dest).name + '.trmtr']
        for st in WD.zt.read_trmmt(str(self.za / (WD.slot_stem(self.body, self.slot) + '.trmmt'))):
            names += [Path(p).name for p in st['trmtr']]
        for n in sorted(set(names)):
            fb_write(base, 'trmtr', self.dest_dir / n)
        self.r['material_files'] = sorted(set(names))
        self.r['material_names'] = ['upperbody_skin', 'body']

    def remap_uvs(self):
        """Every piece's UVs into its atlas rectangle (raw TEXCOORD_0: u right, v up)."""
        AW, AH = self.atlas_size
        for lod, (parts, _) in self.lods.items():
            for p in parts:
                r = self.rects[p.out_mat]
                Hs, Ws = r['src']
                x0, y0 = r['box'][:2]
                ax, ay = r['at']
                uv = p.uv                                 # image space, tile removed
                X = ax + (uv[:, 0] * Ws - x0)
                Y = ay + (uv[:, 1] * Hs - y0)
                raw = np.stack([X / AW, 1.0 - Y / AH], 1).astype('<f4')
                p.vb[:, 28:36] = raw.view(np.uint8).reshape(-1, 8)
                p.out_mat = 'body'

    def run(self, cache):
        self.load()
        self.apply_rules()
        self.overlay()
        plan = self.materials_plan()
        self.plan_body_st = plan['body'][0]
        texs = {}
        for out_mat, (st, src_mat, parts) in plan.items():
            tex = self.recolour(out_mat, st, src_mat, parts, cache)
            if out_mat == WD.CREST_ON[self.recipe['season']]:
                self.crest(tex)
            texs[out_mat] = tex
        self.posed_check()                 # tie clearance (before the pieces become one material)
        files, bm = self.atlas(plan, texs)
        self.materials_one(files, bm)
        self.remap_uvs()
        self.meshes()                      # W10D: one mesh; every piece is now 'body' -> merge the parts
        self.single_part()

    def single_part(self):
        for lod in WD.LODS:
            name = Path(self.dest).name + lod + '.trmsh'
            sm = fb(self.dest_dir / name)
            body = [m for m in sm['Meshes'] if m['Name'].startswith('drs_body_mesh_shape')][0]
            n = sum(p['indexCount'] for p in body['meshParts'])
            part = dict(body['meshParts'][0])
            part.update(indexCount=n, indexOffset=0, MaterialName='body')
            body['meshParts'] = [part]
            fb_write(sm, 'trmsh', self.dest_dir / name)
            self.r.setdefault('mesh', {}).setdefault(lod or 'lod0', {})['parts'] = [['body', n // 3]]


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
                cur[key] = WD.Violet(job['sv_root'], body, season)
            cache = caches.setdefault((season, o['recipe']), {})
            Outfit(job, body, o['recipe'], o['edition'], o['slot'], cur[key], report).run(cache)
            print(body, o, 'done', flush=True)
    (out / 'report.json').write_text(json.dumps(report, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)), encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1])
