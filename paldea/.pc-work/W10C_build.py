"""W10C: build the Uva Spring Uniform on Z-A's own Suspender Pants Set (Blender-side geometry and textures).

blender -b --factory-startup --python W10C_build.py -- <za_root> <sv_root> <out_dir>

Per body (p1, p2):
  * the Violet Uva Spring garment (AE rig-fit stage) is projected onto the Z-A Suspender UV space in 3D
    (W10C_project), giving the Violet colour behind every Z-A texel;
  * palette: a private copy of the stock cloth palette (p0_pallete11_90) gets four Uva cells in its
    unused slots 29-32 (trousers/cuffs, tie, shirt, collar), derived from the Violet albedo and the
    Z-A albedo under them; shade rows follow the stock cell nearest in hue;
  * layer mask: collar island -> layer G, sleeve cuffs -> layer R (trouser indigo), crest -> no RGB layer;
  * albedo: suspender straps -> Violet black (detail kept), Uva crest decal projected from the Violet
    patch onto the Z-A chest (left chest, between tie and strap);
  * tie: the stock Z-A Blazer & Shirt necktie row (same rig, base joints only) is appended to the
    Suspender cloth row as a second mesh part with its own 'necktie' material, pushed out of the shirt;
  * materials: all three Suspender material modes become the Uva material (stock normal/AO/specular kept).
Everything is written under out_dir with the Belted Romper (replay slot) file names; the Python stage
script (W10C_uva_spring.py) aliases the model/mode files, renames the label and seals the receipt.
"""
import json
import math
import os
import shutil
import struct
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W10C_project as Pj  # noqa: E402
import W10C_tex as T  # noqa: E402
import za_trinity as zt  # noqa: E402

zm = T.zm
SCHEMAS = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\schemas\tree\trinity')
LODS = ('', '_lod1', '_lod2')
CELLS = {'trousers': 29, 'tie': 30, 'shirt': 31, 'collar': 32}
SHADE_REF = {'trousers': 8, 'tie': 8, 'shirt': 15, 'collar': 1}   # stock cells whose shade ratio is reused
CREST_CENTER = (0.0505, 1.172)      # metres, wearer's left chest: on the Z-A chest panel island (x 0.034-0.102),
CREST_SCALE = 0.7                   # clear of the placket seam and the tie, tucked against the strap like Violet's
CREST_MIN_X = 0.0345                # placket/chest-panel UV seam on the Z-A shirt
TIE_CLEARANCE = 0.0035


def lin(c):
    c = np.asarray(c, np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(np.asarray(c, np.float64), 0, 1)
    return np.round(np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255).astype(int)


def fb(path):
    return json.loads(zm.to_json(str(path), str(SCHEMAS / (Path(path).suffix[1:] + '.fbs'))))


def fb_write(data, ext, out):
    zm.from_json(json.dumps(data), str(SCHEMAS / (ext + '.fbs')), str(out))
    return out


def components(mask):
    """4-connected components of a boolean image: label array (0 = background)."""
    lab = np.zeros(mask.shape, np.int32)
    h, w = mask.shape
    n = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        n += 1
        stack = [(y0, x0)]
        lab[y0, x0] = n
        while stack:
            y, x = stack.pop()
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    stack.append((yy, xx))
    return lab, n


def upsample2(a):
    """2x bilinear upsample (texel centres preserved) of an H x W x C float image."""
    h, w = a.shape[:2]
    ys = (np.arange(2 * h) + 0.5) / 2 - 0.5
    xs = (np.arange(2 * w) + 0.5) / 2 - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, h - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, w - 1)
    y1, x1 = np.clip(y0 + 1, 0, h - 1), np.clip(x0 + 1, 0, w - 1)
    fy = np.clip(ys - y0, 0, 1)[:, None, None]
    fx = np.clip(xs - x0, 0, 1)[None, :, None]
    top = a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx
    bot = a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx
    return top * (1 - fy) + bot * fy


def dilate(m, r=1):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


class Body:
    def __init__(self, body, za_root, sv_root, out, report):
        self.b, self.za, self.sv, self.out, self.rep = body, Path(za_root), Path(sv_root), Path(out), report
        self.src = f'ik_chara/model_pc/{body}_drs0004_00_suspenders/{body}_drs0004_00'
        self.tie = f'ik_chara/model_pc/{body}_upb0005_00_jacketshirt/{body}_upb0005_00'
        self.dest = f'ik_chara/model_pc/{body}_drs0008_00_short/{body}_drs0008_00'
        self.dest_dir = self.out / 'romfs' / Path(self.dest).parent
        self.dest_dir.mkdir(parents=True, exist_ok=True)
        self.r = report.setdefault(body, {})

    def p(self, rel):
        return self.za / rel

    # ---------------------------------------------------------------- textures
    def project(self):
        npz = self.out / f'{self.b}_projection.npz'
        Pj.main(self.b, str(self.za), self.src + '.trmdl', 'drs_body_mesh_shape', str(self.sv),
                f'ik_chara/model_pc/{self.b}_drs7000_00_academy/{self.b}_drs7000_00.trmdl', 'tex_00', str(npz))
        d = np.load(npz)
        self.P, self.N, self.C = d['pos'], d['nrm'], d['cover']
        self.SV = d['sv_rgb'].astype(np.float64)
        self.dist = d['dist']

    def textures(self):
        folder = Path(self.src).parent
        alb_b = self.p(f'{self.src}_body_00_alb.bntx').read_bytes()
        lym_b = self.p(f'{self.src}_body_00_lym.bntx').read_bytes()
        pal_b = self.p('ik_chara/share/pallete/p0_pallete11_90_alb/p0_pallete11_90_alb.bntx').read_bytes()
        alb = T.decode(alb_b)[0].astype(np.float64)
        lym = T.decode(lym_b)[0].copy()
        pal = T.decode(pal_b)[0].copy()
        h = alb.shape[0]
        assert lym.shape[0] == h and self.C.shape[0] == h
        C, P, N, SV = self.C, self.P, self.N, self.SV
        R, G, B = (lym[..., i] > 127 for i in range(3))
        lum = SV.mean(-1)
        indigo = (SV[..., 2] > SV[..., 0] + 12) & (lum < 90)
        whiteish = (lum > 140) & (SV.max(-1) - SV.min(-1) < 25)

        # collar: UV islands of the shirt layer that sit at the neck and read white on the Violet side
        lab, n = components(C & B)
        collar = np.zeros_like(C)
        for k in range(1, n + 1):
            isl = lab == k
            if isl.sum() < 200:
                continue
            high = (P[..., 1][isl] > 1.24).mean()
            white = whiteish[isl].mean()
            if high > 0.8 and white > 0.45:
                collar |= isl
        # cuffs: the native Z-A cuff panels, i.e. whole UV islands of the sleeve that sit at the wrist
        # (the Violet design has Uva cuffs; snapping to the Z-A panel keeps the purple on the stock seam)
        sleeve = C & B & (np.abs(P[..., 0]) > 0.22)
        lab_s, n_s = components(sleeve)
        cuff = np.zeros_like(C)
        cuff_info = []
        for sign in (-1, 1):
            side = sleeve & (np.sign(P[..., 0]) == sign)
            far = side & (np.abs(P[..., 0]) >= np.percentile(np.abs(P[..., 0][side]), 99))
            wrist = P[far].mean(0)
            dist = np.linalg.norm(P - wrist, axis=-1)
            for k in range(1, n_s + 1):
                isl = (lab_s == k) & side
                if isl.sum() < 50:
                    continue
                if np.percentile(dist[isl], 95) < 0.06:
                    cuff |= isl
                    cuff_info.append({'side': 'left' if sign > 0 else 'right', 'texels': int(isl.sum()),
                                      'violet_indigo_share': round(float(indigo[isl].mean()), 3),
                                      'max_dist_to_wrist_m': round(float(dist[isl].max()), 4)})
        # texture gutter around the cuff islands, so lower mips keep the edge purple
        cuff |= dilate(cuff, 12) & ~C & ~R & ~G
        self.r['cuff_islands'] = cuff_info
        # suspender straps: unlayered rust-coloured albedo (brass hardware has a higher green/red ratio)
        unl = C & ~R & ~G & ~B
        a8 = alb
        rust = unl & (a8[..., 0] > a8[..., 2] + 30) & (a8[..., 1] < a8[..., 0] * 0.8)
        brass = a8[..., 1] > a8[..., 0] * 0.82
        lab_u, n_u = components(unl)
        strap = np.zeros_like(C)
        for k in range(1, n_u + 1):
            isl = lab_u == k
            if isl.sum() > 500 and rust[isl].mean() > 0.4:      # the strap island(s): mostly rust leather
                strap |= isl & ~brass
        # include the texture gutter around the strap island so mip levels don't bleed rust at the edges
        gutter = ~R & ~G & ~B & (a8[..., 0] > a8[..., 2] + 30) & (a8[..., 1] < a8[..., 0] * 0.8)
        strap |= dilate(strap, 8) & gutter & ~C
        # hip pocket facings: dark unlayered pieces below the belt -> deep Uva indigo (trouser layer)
        lum_z = alb[..., :3].mean(-1)
        facing = unl & (P[..., 1] > 0.80) & (P[..., 1] < 0.94) & (lum_z < 90)
        facing |= dilate(facing, 6) & ~C & ~R & ~G & ~B & (lum_z < 90)
        self.r['texels'] = {'collar': int(collar.sum()), 'cuff': int(cuff.sum()), 'strap': int(strap.sum()),
                            'pocket_facing': int(facing.sum())}

        # palette cells from Violet colour over Z-A albedo (linear, multiply shading)
        regions = {'trousers': C & R & indigo, 'shirt': C & B & ~collar & ~cuff & (lum > 70) & ~indigo,
                   'collar': collar & whiteish}
        cells = {}
        for name, m in regions.items():
            target = np.median(SV[m], 0)
            under = np.median(lin(alb[..., :3][m]), 0)
            cells[name] = (target, np.clip(lin(target) / np.maximum(under, 1e-3), 0, 1))
        tie_sv = self.sv_tie_colour()
        cells['tie'] = (tie_sv, np.clip(lin(tie_sv) / lin([248, 248, 248]), 0, 1))
        cell_px = {}
        for name, (target, c) in cells.items():
            ref = SHADE_REF[name] - 1
            top_ref, sh_ref = lin(pal[0:2, ref * 2:ref * 2 + 2, :3].reshape(-1, 3).mean(0)), \
                lin(pal[2:4, ref * 2:ref * 2 + 2, :3].reshape(-1, 3).mean(0))
            shade = np.clip(c * sh_ref / np.maximum(top_ref, 1e-4), 0, 1)
            i = CELLS[name] - 1
            pal[0:2, i * 2:i * 2 + 2, :3] = srgb(c)
            pal[2:4, i * 2:i * 2 + 2, :3] = srgb(shade)
            cell_px[name] = {'cell': CELLS[name], 'violet_srgb': [int(v) for v in np.round(target)],
                             'cell_srgb': srgb(c).tolist(), 'shade_srgb': srgb(shade).tolist(),
                             'shade_reference_cell': SHADE_REF[name]}
        self.r['palette'] = cell_px

        # layer mask edits
        lym[collar, 0], lym[collar, 1], lym[collar, 2] = 0, 255, 0
        lym[cuff, 0], lym[cuff, 1], lym[cuff, 2] = 255, 0, 0
        lym[facing, 0], lym[facing, 1], lym[facing, 2] = 255, 0, 0

        # strap recolour: Violet black with the Z-A strap detail (pre-divided by base-layer tint 1)
        pal1 = lin(pal[0:2, 0:2, :3].reshape(-1, 3).mean(0))
        L = lin(alb[..., :3]).mean(-1)
        mean_L = L[strap].mean()
        sv_strap = np.median(SV[unl & (lum < 40)], 0) if (unl & (lum < 40)).sum() > 50 else np.array([12, 11, 13.])
        want = np.maximum(lin(sv_strap), lin([20, 19, 23]))      # keep a readable dark, not crushed black
        albl = lin(alb[..., :3])
        albl[strap] = np.clip((want / pal1)[None] * (L[strap] / mean_L)[:, None], 0, 1)
        albl[facing] = np.clip(L[facing] * 2.2, 0, 1)[:, None]          # neutral, darker than the trousers
        self.r['strap_violet_srgb'] = [int(v) for v in sv_strap]

        # crest decal: painted into a 2048 albedo (fabric upsampled 2x), kept inside the shirt layer and
        # pre-divided by the shirt cell, so its edge is not limited by the 1024 layer mask
        shirt_cell = cells['shirt'][1]
        hi = 2 * h
        albl = upsample2(albl)
        crest_a, crest_rgb = self.crest(hi)
        cm = crest_a > 0.004
        a = crest_a[cm][:, None]
        albl[cm] = albl[cm] * (1 - a) + np.clip(lin(crest_rgb[cm]) / np.maximum(shirt_cell, 1e-3), 0, 1) * a
        self.r['texels']['crest_2048'] = int((crest_a > 0.5).sum())

        alb_out = np.concatenate([srgb(albl), np.full((hi, hi, 1), 255)], -1).astype(np.uint8)
        out = {}
        out['alb'] = T.encode_resized(alb_out, alb_b)
        out['lym'] = T.encode_into(lym, lym_b)
        out['pal'] = T.encode_into(pal, pal_b)
        # readback of the palette cells after BC7 encoding
        back = T.decode(out['pal'])[0]
        for name, info in cell_px.items():
            i = info['cell'] - 1
            got = back[0:2, i * 2:i * 2 + 2, :3].reshape(-1, 3).mean(0)
            info['encoded_srgb'] = [int(v) for v in np.round(got)]
            info['encode_error'] = float(np.abs(got - np.array(info['cell_srgb'])).max())
        names = {'alb': f'{Path(self.dest).name}_uva_alb.bntx', 'lym': f'{Path(self.dest).name}_uva_lym.bntx',
                 'pal': f'{Path(self.dest).name}_uva_pal.bntx'}
        for k, raw in out.items():
            (self.dest_dir / names[k]).write_bytes(raw)
        self.tex_names = names
        for k, arr in (('alb', alb_out), ('lym', np.concatenate([lym[..., :3], np.full(lym.shape[:2] + (1,), 255, np.uint8)], -1))):
            T.png(arr, self.out / f'{self.b}_uva_{k}.png')

    def sv_tie_colour(self):
        tex = T.decode((self.sv / 'ik_chara/share/ae_academy/cm_drs0000_00_tops00_00_00_alb/cm_drs0000_00_tops00_00_00_alb.bntx').read_bytes())[0]
        return np.median(tex[40:150, 240:280, :3].reshape(-1, 3).astype(np.float64), 0)

    def crest(self, size):
        """Violet chest crest redrawn at 0.1 mm/px and supersampled onto the Z-A chest at `size` texels.

        The shield outline comes from the Violet crest patch geometry (its triangles rasterised in the
        crest plane), the interior from a Catmull-Rom sample of the Violet albedo with light sharpening."""
        sv = Pj.model_parts(str(self.sv), f'ik_chara/model_pc/{self.b}_drs7000_00_academy/{self.b}_drs7000_00.trmdl', 'tex_00')
        part, = [s for s in sv.submeshes if s.material == 'tops00']
        tex = T.decode(zt.read_file(sv.materials['tops00'].texture('BaseColorMap')))[0][..., :3].astype(np.float64)
        th, tw = tex.shape[:2]
        tri = np.asarray(part.indices).reshape(-1, 3)
        uv = part.attrs['TEXCOORD_0'].astype(np.float64)
        pos = part.attrs['POSITION'][:, :3].astype(np.float64)
        cen = uv[tri].mean(1) * [tw, th]
        x0, y0, x1, y1 = 225, 180, 292, 262
        keep = (cen[:, 0] > x0) & (cen[:, 0] < x1) & (cen[:, 1] > y0) & (cen[:, 1] < y1)
        ptri = tri[keep]
        a, b, c = pos[ptri[:, 0]], pos[ptri[:, 1]], pos[ptri[:, 2]]
        n = np.cross(b - a, c - a).sum(0)
        n /= np.linalg.norm(n)
        e1 = np.cross([0, 1.0, 0], n)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(n, e1)
        used = np.unique(ptri)
        c_sv = pos[used].mean(0)
        q = np.stack([(pos - c_sv) @ e1, (pos - c_sv) @ e2], 1)
        E = np.abs(q[used]).max() * 1.05
        S = int(np.ceil(2 * E / 0.0001))
        plane_uv = np.stack([(q[:, 0] + E) / (2 * E), (E - q[:, 1]) / (2 * E)], 1)
        attr = np.concatenate([uv, np.zeros((len(uv), 1))], 1)
        UVr, _, Cr = Pj.rasterise(attr, attr, plane_uv, ptri, S)
        # Catmull-Rom sample of the Violet albedo at the interpolated UVs
        px, py = UVr[..., 0] * tw - 0.5, UVr[..., 1] * th - 0.5
        ix, iy = np.floor(px).astype(int), np.floor(py).astype(int)
        fx, fy = px - ix, py - iy

        def cr(t):
            return np.stack([((-t + 2) * t - 1) * t / 2, (((3 * t - 5) * t) * t + 2) / 2,
                             ((-3 * t + 4) * t + 1) * t / 2, ((t - 1) * t * t) / 2], -1)
        wx, wy = cr(fx), cr(fy)
        rgb = np.zeros(Cr.shape + (3,))
        for j in range(4):
            for i in range(4):
                sx = np.clip(ix + i - 1, 0, tw - 1)
                sy = np.clip(iy + j - 1, 0, th - 1)
                rgb += tex[sy, sx] * (wx[..., i] * wy[..., j])[..., None]
        blur = rgb.copy()
        for axis in (0, 1):
            blur = (np.roll(blur, 2, axis) + 4 * np.roll(blur, 1, axis) + 6 * blur
                    + 4 * np.roll(blur, -1, axis) + np.roll(blur, -2, axis)) / 16
        rgb = np.clip(rgb + 0.6 * (rgb - blur), 0, 255)
        alpha = Cr.astype(np.float64)

        # Z-A chest at the target resolution
        za = Pj.model_parts(str(self.za), self.src + '.trmdl')
        body, = [s for s in za.submeshes if s.name == 'drs_body_mesh_shape']
        P, N, C = Pj.rasterise(body.attrs['POSITION'][:, :3], body.attrs['NORMAL'][:, :3], body.attrs['TEXCOORD_0'],
                               np.asarray(body.indices).reshape(-1, 3), size)
        cx, cy = CREST_CENTER
        sel = C & (np.abs(P[..., 0] - cx) < 0.004) & (np.abs(P[..., 1] - cy) < 0.004) & (N[..., 2] > 0.3)
        c_za = np.array([cx, cy, P[..., 2][sel].max()])
        near = C & (np.linalg.norm(P - c_za, axis=-1) < 0.04) & ((N @ n) > 0.3) & (P[..., 0] >= CREST_MIN_X)
        mask = np.zeros((size, size))
        out = np.zeros((size, size, 3))
        gx = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) / 2
        gy = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) / 2
        subs = [(-0.375 + 0.25 * i, -0.375 + 0.25 * j) for i in range(4) for j in range(4)]
        ys, xs = np.nonzero(near)
        acc_a = np.zeros(len(ys))
        acc_c = np.zeros((len(ys), 3))
        okx = (C[ys, (xs + 1) % size] & C[ys, xs - 1]).astype(float)
        oky = (C[(ys + 1) % size, xs] & C[ys - 1, xs]).astype(float)
        for dx, dy in subs:
            p = P[ys, xs] + gx[ys, xs] * (dx * okx)[:, None] + gy[ys, xs] * (dy * oky)[:, None] - c_za
            u = (p @ e1) / CREST_SCALE
            v = (p @ e2) / CREST_SCALE
            rx = (u + E) / (2 * E) * S - 0.5
            ry = (E - v) / (2 * E) * S - 0.5
            inside = (rx >= 0) & (ry >= 0) & (rx < S - 1) & (ry < S - 1)
            rxi = np.clip(rx.astype(int), 0, S - 1)
            ryi = np.clip(ry.astype(int), 0, S - 1)
            al = alpha[ryi, rxi] * inside
            acc_a += al
            acc_c += rgb[ryi, rxi] * al[:, None]
        mask[ys, xs] = acc_a / len(subs)
        hit = acc_a > 0
        out[ys[hit], xs[hit]] = acc_c[hit] / acc_a[hit][:, None]
        ext = np.abs(q[used]).max(0)
        self.r['crest'] = {'violet_center_m': [round(float(v), 4) for v in c_sv], 'za_center_m': [round(float(v), 4) for v in c_za],
                           'scale': CREST_SCALE, 'violet_patch_triangles': int(len(ptri)), 'redraw_px': S,
                           'width_m': round(float(ext[0] * 2 * CREST_SCALE), 4), 'height_m': round(float(ext[1] * 2 * CREST_SCALE), 4),
                           'za_texels_across': int((mask > 0.5).sum(1).max())}
        return mask, out

    # ---------------------------------------------------------------- tie
    def tie_merge(self):
        tie_meshes = {}
        for lod in LODS:
            sm = fb(self.p(self.src + lod + '.trmsh'))
            sb = fb(self.p(self.src + lod + '.trmbf'))
            tm = fb(self.p(self.tie + lod + '.trmsh'))
            tb = fb(self.p(self.tie + lod + '.trmbf'))
            bi = [i for i, m in enumerate(sm['Meshes']) if m['Name'] == 'drs_body_mesh_shape' + lod][0]
            si = [i for i, m in enumerate(sm['Meshes']) if m['Name'] == 'drs_upperbodyskin_mesh_shape' + lod][0]
            ti = [i for i, m in enumerate(tm['Meshes']) if m['Name'] == 'upb_necktie_mesh_shape' + lod][0]
            body, tie = sm['Meshes'][bi], tm['Meshes'][ti]
            assert body['vertexDeclaration'] == tie['vertexDeclaration'], 'vertex layout differs'
            stride = body['vertexDeclaration'][0]['vertexElementSizes'][0]['elementSize']
            bv = bytearray(sb['TRMeshBuffers'][bi]['VertexBuffer'][0]['Bytes'])
            bidx = bytearray(sb['TRMeshBuffers'][bi]['IndexBuffer'][0]['Bytes'])
            tv = bytearray(tb['TRMeshBuffers'][ti]['VertexBuffer'][0]['Bytes'])
            tidx = np.frombuffer(bytes(tb['TRMeshBuffers'][ti]['IndexBuffer'][0]['Bytes']), '<u2').astype(np.int64)
            nb, nt = len(bv) // stride, len(tv) // stride
            assert len(sb['TRMeshBuffers'][bi]['VertexBuffer']) == 1 and len(tb['TRMeshBuffers'][ti]['VertexBuffer']) == 1
            # joint palette remap (tie uses base-rig joints only)
            pal = [w.get('RigIndex', 0) for w in body['boneWeight']]
            first = len(pal)
            remap = {}
            for j, w in enumerate(tie['boneWeight']):
                rig = w.get('RigIndex', 0)
                if rig not in pal:
                    pal.append(rig)
                    body['boneWeight'].append(dict(w))
                remap[j] = pal.index(rig)
            assert len(pal) < 256
            tvn = np.frombuffer(bytes(tv), np.uint8).reshape(nt, stride).copy()
            lut = np.array([remap.get(j, 0) for j in range(256)], np.uint8)
            tvn[:, 36:40] = lut[tvn[:, 36:40]]
            # push the tie out of the Z-A shirt (and neck skin for the neckband)
            pos = tvn[:, 0:12].copy().view('<f4').reshape(nt, 3).astype(np.float64)
            bpos = np.frombuffer(bytes(bv), np.uint8).reshape(nb, stride)[:, 0:12].copy().view('<f4').reshape(nb, 3)
            btri = np.frombuffer(bytes(bidx), '<u2').reshape(-1, 3)
            sk_v = bytes(sb['TRMeshBuffers'][si]['VertexBuffer'][0]['Bytes'])
            sk_pos = np.frombuffer(sk_v, np.uint8).reshape(-1, stride)[:, 0:12].copy().view('<f4').reshape(-1, 3)
            sk_tri = np.frombuffer(bytes(sb['TRMeshBuffers'][si]['IndexBuffer'][0]['Bytes']), '<u2').reshape(-1, 3)
            shirt = BVHTree.FromPolygons([Vector(v) for v in bpos], btri.tolist(), all_triangles=True)
            neck = BVHTree.FromPolygons([Vector(v) for v in sk_pos], sk_tri.tolist(), all_triangles=True)
            need = np.zeros(nt)
            for i, v in enumerate(pos):
                trees = (neck,) if v[1] > 1.24 else (shirt, neck)
                for tree in trees:
                    loc, nrm, _, _ = tree.find_nearest(Vector(v))
                    if loc is None:
                        continue
                    d = (Vector(v) - loc).dot(nrm)
                    if (Vector(v) - loc).length < 0.03 and d < TIE_CLEARANCE:
                        need[i] = max(need[i], TIE_CLEARANCE - d)
            # move the tie as a cloth layer: smooth, max-preserving forward offset (+Z) so front/back move together
            off = np.zeros(nt)
            for i in range(nt):
                dd = np.linalg.norm(pos - pos[i], axis=1)
                off[i] = (need * np.exp(-(dd / 0.012) ** 2)).max()
            pos[:, 2] += off
            tvn[:, 0:12] = pos.astype('<f4').view(np.uint8).reshape(nt, 12)
            # append vertices/indices and the part
            bv.extend(tvn.tobytes())
            old_count = len(bidx) // 2
            bidx.extend((tidx + nb).astype('<u2').tobytes())
            assert nb + nt < 65536
            part = dict(body['meshParts'][0])
            part.update(indexCount=len(tidx), indexOffset=old_count, MaterialName='necktie', vertexDeclarationIndex=0)
            body['meshParts'].append(part)
            allp = np.concatenate([bpos, pos])
            lo, hi = allp.min(0), allp.max(0)
            body['boundingBox'] = {'MinBound': dict(zip('XYZ', map(float, lo))), 'MaxBound': dict(zip('XYZ', map(float, hi)))}
            c = (lo + hi) / 2
            body['clipSphere'] = {'X': float(c[0]), 'Y': float(c[1]), 'Z': float(c[2]),
                                  'Radius': float(np.linalg.norm(allp - c, axis=1).max())}
            sb['TRMeshBuffers'][bi]['VertexBuffer'][0]['Bytes'] = list(bv)
            sb['TRMeshBuffers'][bi]['IndexBuffer'][0]['Bytes'] = list(bidx)
            name = Path(self.dest).name + lod
            sm['bufferFilePath'] = name + '.trmbf'
            fb_write(sm, 'trmsh', self.dest_dir / (name + '.trmsh'))
            fb_write(sb, 'trmbf', self.dest_dir / (name + '.trmbf'))
            tie_meshes[lod or 'lod0'] = {'tie_vertices': nt, 'tie_indices': int(len(tidx)), 'max_push_m': round(float(off.max()), 4),
                                         'pushed_vertices': int((off > 1e-4).sum()), 'body_vertices': nb,
                                         'added_palette_joints': len(pal) - first}
        self.r['tie'] = tie_meshes

    # ---------------------------------------------------------------- materials
    def materials(self):
        tie_mat = [m for m in fb(self.p(self.tie + '.trmtr'))['Materials'] if m['Name'] == 'tops'][0]
        tie_folder = Path(self.tie).parent.name
        src_folder = Path(self.src).parent.name
        for suffix in ('', '_00', '_01'):
            d = fb(self.p(self.src + suffix + '.trmtr'))
            for m in d['Materials']:
                for t in m['Textures']:
                    if '/' not in t['File']:
                        t['File'] = f'../{src_folder}/{t["File"]}'
                if m['Name'] == 'body':
                    for t in m['Textures']:
                        if t['Name'] == 'BaseColorMap':
                            t['File'] = self.tex_names['alb']
                        elif t['Name'] == 'LayerMaskMap':
                            t['File'] = self.tex_names['lym']
                        elif t['Name'] == 'ColorTableMap':
                            t['File'] = self.tex_names['pal']
                    ints = {p['Name']: p for p in m['IntParams']}
                    ints['BaseColorIndex1']['Value'] = CELLS['trousers']
                    ints['BaseColorIndex2']['Value'] = CELLS['collar']
                    ints['BaseColorIndex3']['Value'] = CELLS['shirt']
                    ints['BaseColorIndex4']['Value'] = 1
                    body_normal = [t['File'] for t in m['Textures'] if t['Name'] == 'NormalMap'][0]
            tm = json.loads(json.dumps(tie_mat))
            tm['Name'] = 'necktie'
            for t in tm['Textures']:
                if '/' not in t['File']:
                    t['File'] = f'../{tie_folder}/{t["File"]}'
                if t['Name'] == 'ColorTableMap':
                    t['File'] = self.tex_names['pal']
            ints = {p['Name']: p for p in tm['IntParams']}
            ints['BaseColorIndex4']['Value'] = CELLS['tie']
            d['Materials'].append(tm)
            fb_write(d, 'trmtr', self.dest_dir / (Path(self.dest).name + suffix + '.trmtr'))
        self.r['materials'] = {'body': 'stock Suspender body material, Uva albedo/mask/palette, stock normal/AO/specular/rim',
                               'necktie': 'stock Blazer & Shirt tops material, palette -> Uva tie cell %d' % CELLS['tie'],
                               'body_normal_map': body_normal}

    def run(self):
        self.project()
        self.textures()
        self.tie_merge()
        self.materials()


def main(za_root, sv_root, out):
    report = {}
    for body in ('p2', 'p1'):
        Body(body, za_root, sv_root, out, report).run()
        print(body, 'done', flush=True)
    (Path(out) / 'build_report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:][:3])
