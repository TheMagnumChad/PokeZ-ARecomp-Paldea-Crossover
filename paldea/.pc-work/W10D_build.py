"""W10D: Academy uniforms composed from stock Z-A garments, re-dressed from the player's Violet copy (Blender side).

blender -b --factory-startup --python W10D_build.py -- <job.json>
job = {"za_root", "sv_root", "out", "outfits": [{"recipe", "edition": "uva"|"naranja", "slot": "206"|"208"|"210"}],
       "bodies": ["p1", "p2"]}

Every outfit is one All-in-One model written under the replay slot's own file names:
  * mesh rows: the top garment's upperbody_skin row (stock) + one 'drs_body_mesh_shape' row whose mesh parts
    are the stock Z-A garment pieces (e.g. Suspender shirt, Chino legs, Blazer tie), each with its own material;
  * geometry, UVs, normals, AO, specular, rim, skin weights and cloth skeleton are stock Z-A. BLEND_INDEX in
    Z-A meshes holds global rig joint indices, so parts are merged WITHOUT any index remapping (the W10C tie
    bug: remapping them as palette slots moved the upper tie onto finger/arm joints);
  * colours: the Violet garment (AE rig fit, same rest pose) is projected onto each Z-A material's texel space;
    the projected colours are clustered into at most three layer colours (layer mask R/G/B -> private palette
    cells 29-31, shade rows from the stock cell the channel used); everything else (crest, straps, piping,
    hardware) is A-only, whose colour is the albedo itself (cell 32 = white, stock shade ratio);
  * the Violet crest is redrawn from the Violet crest patch at 0.1 mm/px and supersampled into a 2x albedo,
    A-only so its colours are exact (W10C put it in the shirt layer, where the shader keeps only luminance).
Outputs: out/romfs/<slot files>, out/<body>_<recipe>_<edition>_*.png previews of the textures, out/report.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W10C_build as WB  # noqa: E402  (lin, srgb, fb, fb_write, components, dilate, upsample2)
import W10C_project as Pj  # noqa: E402
import W10C_tex as T  # noqa: E402
import W10D_pose as PO  # noqa: E402
import za_trinity as zt  # noqa: E402

lin, srgb, fb, fb_write = WB.lin, WB.srgb, WB.fb, WB.fb_write
LODS = ('', '_lod1', '_lod2')
CELLS = (29, 30, 31, 32)                   # R, G, B layer cells; A cell = white (layer A is off)
LAYER_SCALES = (1.0, 1.0, 1.0, 0.0)        # LayerMaskScale1-4 written on every layered uniform material
SLOTS = {'205': 'drs0003_01_sweat', '206': 'drs0004_00_suspenders', '207': 'drs0006_00_ju',
         '208': 'drs0008_00_short', '210': 'drs0010_00_hlongsalopette'}
# Violet draws the crest with MetallicMap 0.5 (Uva silver, Naranja gold); Z-A's cloth shader is matte, so the
# crest gets a metal-like tone (contrast + lift around its own mean) to read as a badge, not a faint print
METAL_GAIN, METAL_LIFT = 1.25, 14.0
SRC = {'susp': 'drs0004_00_suspenders', 'blazer': 'upb0005_00_jacketshirt', 'vest': 'upb0008_00_knitvest',
       'chino': 'lwb0004_00_tapered', 'tshirt': 'upb0020_00_tshirt', 'shorts': 'lwb0012_00_shorttapered'}
MODE = {'uva': 'tex_00', 'naranja': 'normal'}
SEASON = {'spring': 0, 'summer': 1, 'autumn': 2, 'winter': 3}
# Violet crest patch in the season's tops albedo (512 px): x0, y0, x1, y1, colour-key the background?
CREST = {0: (225, 180, 292, 249, False), 1: (55, 255, 160, 330, False),
         2: (15, 185, 100, 295, False), 3: (300, 252, 350, 302, 'uva')}   # key: True / edition it applies to
# Violet colour sources for pieces whose Z-A counterpart sits elsewhere than Violet's (nearest-surface
# projection would read the shirt behind them): rectangles in the season's tops albedo (512 px)
SAMPLE = {0: {'tie': (238, 20, 282, 170), 'collar': (172, 20, 204, 230), 'strap': (150, 262, 355, 380)},
          1: {'tie': (240, 20, 288, 190), 'collar': (176, 20, 214, 220)},
          2: {'tie': (72, 112, 118, 180), 'collar': (30, 30, 150, 90)},
          3: {'tie': (153, 265, 187, 355), 'collar': (165, 395, 345, 435)}}
TIE_CLEARANCE = 0.004
# per-texel Violet colour on a Z-A panel (prints / mixed panels): off. Previews showed it only adds artifacts:
# Violet pinstripes break up on the Z-A trouser UVs, and Violet details under a closed jacket (zip, vest) land on
# the Z-A shirt. Every Z-A panel takes one Violet colour (its majority, or a rare colour holding >= 40 % of it)
PER_TEXEL = False
# part = (source, mesh row, output material, rule)
RECIPES = {
    'spring_wide': dict(season='spring', skin=('susp', 'drs_upperbodyskin_mesh_shape'), skel='susp',
                        parts=[('susp', 'drs_body_mesh_shape', 'body', None),
                               ('blazer', 'upb_necktie_mesh_shape', 'necktie', 'overlay')]),
    'spring_slim': dict(season='spring', skin=('susp', 'drs_upperbodyskin_mesh_shape'), skel='susp',
                        parts=[('susp', 'drs_body_mesh_shape', 'body', 'drop_trousers'),
                               ('chino', 'lwb_pants_mesh_shape', 'bottoms', None),
                               ('blazer', 'upb_necktie_mesh_shape', 'necktie', 'overlay')]),
    # Z-A has no collared short-sleeve shirt: V-Neck T-Shirt body + the Suspender shirt's own collar panels
    'summer': dict(season='summer', skin=('tshirt', 'upb_skin_mesh_shape'), skel='susp',
                   parts=[('tshirt', 'upb_mesh_shape', 'body', None),
                          ('susp', 'drs_body_mesh_shape', 'collar', 'collar_only'),
                          ('shorts', 'lwb_pants_mesh_shape', 'bottoms', None),
                          ('blazer', 'upb_necktie_mesh_shape', 'necktie', 'overlay')]),
    'autumn': dict(season='autumn', skin=('vest', 'upb_skin_mesh_shape'), skel=None,
                   parts=[('vest', 'upb_tops_mesh_shape', 'body', None),
                          ('shorts', 'lwb_pants_mesh_shape', 'bottoms', None),
                          ('blazer', 'upb_necktie_mesh_shape', 'necktie', 'overlay_under')]),
    'winter': dict(season='winter', skin=('blazer', 'upb_upperbodyskin_mesh_shape'), skel='blazer',
                   parts=[('blazer', 'upb_jacket_mesh_shape', 'body', None),
                          ('blazer', 'upb_shirt_mesh_shape', 'body', None),
                          ('blazer', 'upb_necktie_mesh_shape', 'necktie', None),
                          ('chino', 'lwb_pants_mesh_shape', 'bottoms', None)]),
}
CREST_ON = {'spring': 'body', 'summer': 'body', 'autumn': 'body', 'winter': 'body'}


def stem(body, key):
    folder = f'{body}_{SRC.get(key, key)}'
    return f'ik_chara/model_pc/{folder}/{folder.rsplit("_", 1)[0]}'


def slot_stem(body, slot):
    folder = f'{body}_{SLOTS[slot]}'
    return f'ik_chara/model_pc/{folder}/{folder.rsplit("_", 1)[0]}'


def srgb_lab(c):
    """sRGB 0-255 -> CIE Lab (D65)."""
    L = lin(c)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = L @ M.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


# ------------------------------------------------------------------ mesh access
class Part:
    """One stock mesh row at one LOD, as raw vertex bytes + JSON (vertex layout untouched)."""

    def __init__(self, za, st, mesh, lod):
        self.sm = fb(Path(za) / (st + lod + '.trmsh'))
        self.sb = fb(Path(za) / (st + lod + '.trmbf'))
        self.i = [k for k, m in enumerate(self.sm['Meshes']) if m['Name'] == mesh + lod][0]
        self.mesh = self.sm['Meshes'][self.i]
        self.stride = self.mesh['vertexDeclaration'][0]['vertexElementSizes'][0]['elementSize']
        bufs = self.sb['TRMeshBuffers'][self.i]
        assert len(bufs['VertexBuffer']) == 1
        self.vb = np.frombuffer(bytes(bufs['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, self.stride).copy()
        self.tri = np.frombuffer(bytes(bufs['IndexBuffer'][0]['Bytes']), '<u2').reshape(-1, 3).astype(np.int64)
        self.parts = self.mesh['meshParts']
        assert len(self.parts) == 1, f'{mesh}{lod}: {len(self.parts)} parts'
        self.material = self.parts[0]['MaterialName']

    @property
    def pos(self):
        return self.vb[:, 0:12].copy().view('<f4').reshape(-1, 3).astype(np.float64)

    @property
    def uv(self):
        """UV in image space (row 0 = top), as za_trinity returns it."""
        uv = self.vb[:, 28:36].copy().view('<f4').reshape(-1, 2).astype(np.float64)
        uv -= np.floor(uv.min(0))            # some Z-A meshes sit in another UV tile (V-Neck T-Shirt: v 2..3)
        return np.stack([uv[:, 0], 1.0 - uv[:, 1]], 1)

    def set_pos(self, pos):
        self.vb[:, 0:12] = pos.astype('<f4').view(np.uint8).reshape(-1, 12)


def material_of(za, st, name):
    d = fb(Path(za) / (st + '.trmtr'))
    m, = [m for m in d['Materials'] if m['Name'] == name]
    return m


def tex_path(za, st, file):
    return Path(za) / Path(st).parent / file


def rasterise(pos, uv, tri, H, W):
    """Per-texel 3D position for a mesh in its UV space (rectangular textures), plus coverage."""
    P = np.zeros((H, W, 3))
    C = np.zeros((H, W), bool)
    px = uv * [W, H]
    for a, b, c in tri:
        pa, pb, pc = px[a], px[b], px[c]
        x0, y0 = np.floor(np.minimum(np.minimum(pa, pb), pc)).astype(int)
        x1, y1 = np.ceil(np.maximum(np.maximum(pa, pb), pc)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
        if x1 < x0 or y1 < y0:
            continue
        d = (pb[1] - pc[1]) * (pa[0] - pc[0]) + (pc[0] - pb[0]) * (pa[1] - pc[1])
        if abs(d) < 1e-12:
            continue
        ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        qx, qy = xs + 0.5, ys + 0.5
        w0 = ((pb[1] - pc[1]) * (qx - pc[0]) + (pc[0] - pb[0]) * (qy - pc[1])) / d
        w1 = ((pc[1] - pa[1]) * (qx - pc[0]) + (pa[0] - pc[0]) * (qy - pc[1])) / d
        w2 = 1 - w0 - w1
        ins = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if ins.any():
            w = np.stack([w0[ins], w1[ins], w2[ins]], 1)
            P[ys[ins], xs[ins]] = w @ pos[[a, b, c]]
            C[ys[ins], xs[ins]] = True
    return P, C


# ------------------------------------------------------------------ Violet design source
class Violet:
    def __init__(self, sv_root, body, season):
        k = SEASON[season]
        self.root, self.k = sv_root, k
        self.rel = f'ik_chara/model_pc/{body}_drs700{k}_00_academy/{body}_drs700{k}_00.trmdl'
        self.models = {e: Pj.model_parts(sv_root, self.rel, m) for e, m in MODE.items()}
        verts, faces, fuv, fmat, base = [], [], [], [], 0
        model = self.models['uva']
        for s in model.submeshes:
            if s.material.endswith('_skin'):
                continue                   # never project Violet skin (bare arms/legs) onto Z-A cloth
            t = np.asarray(s.indices).reshape(-1, 3)
            verts.append(s.attrs['POSITION'][:, :3].astype(np.float64))
            faces.append(t + base)
            fuv.append(s.attrs['TEXCOORD_0'][t].astype(np.float64))
            fmat += [s.material] * len(t)
            base += len(s.attrs['POSITION'])
        self.V, self.F, self.FUV = np.concatenate(verts), np.concatenate(faces), np.concatenate(fuv)
        self.FM = np.array(fmat)
        self.bvh = BVHTree.FromPolygons([Vector(v) for v in self.V], self.F.tolist(), all_triangles=True)
        self.tex = {}
        for e, m in self.models.items():
            for name in set(self.FM):
                path = m.materials[name].texture('BaseColorMap')
                self.tex[e, name] = T.decode(zt.read_file(path))[0][..., :3].astype(np.float64)

    def project(self, P, C):
        """Per texel: (face, uv on the Violet texture, distance)."""
        ys, xs = np.nonzero(C)
        fi = np.full(len(ys), -1)
        uvs = np.zeros((len(ys), 2))
        dist = np.full(len(ys), np.inf)
        for n, (y, x) in enumerate(zip(ys, xs)):
            loc, _, f, d = self.bvh.find_nearest(Vector(P[y, x]))
            if loc is None:
                continue
            a, b, c = self.V[self.F[f]]
            v0, v1, v2 = b - a, c - a, np.array(loc) - a
            d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
            den = d00 * d11 - d01 * d01 or 1e-12
            w1 = (d11 * d20 - d01 * d21) / den
            w2 = (d00 * d21 - d01 * d20) / den
            uvs[n] = (1 - w1 - w2) * self.FUV[f, 0] + w1 * self.FUV[f, 1] + w2 * self.FUV[f, 2]
            fi[n], dist[n] = f, d
        return ys, xs, fi, uvs, dist

    def sample(self, edition, fi, uvs):
        out = np.zeros((len(fi), 3))
        for name in set(self.FM[fi[fi >= 0]]):
            sel = (fi >= 0) & (self.FM[np.maximum(fi, 0)] == name)
            img = self.tex[edition, name]
            h, w = img.shape[:2]
            out[sel] = img[np.clip((uvs[sel, 1] * h).astype(int), 0, h - 1), np.clip((uvs[sel, 0] * w).astype(int), 0, w - 1)]
        return out

    def sample_rect(self, edition, what):
        rect = SAMPLE[self.k].get(what)
        if rect is None:
            return None
        img = self.tex[edition, f'tops0{self.k}']
        f = img.shape[1] / 512
        x0, y0, x1, y1 = (int(v * f) for v in rect)
        return np.median(img[y0:y1, x0:x1].reshape(-1, 3), 0)

    def crest(self, edition, size_hint=0.0001):
        """Crest patch redrawn in its own plane: (alpha, rgb, plane origin/axes, extent, metres/px)."""
        x0, y0, x1, y1, key = CREST[self.k]
        model = self.models[edition]
        mat = f'tops0{self.k}'
        tex = self.tex[edition, mat]
        th, tw = tex.shape[:2]
        sx = tw / 512
        x0, y0, x1, y1 = x0 * sx, y0 * sx, x1 * sx, y1 * sx
        tri_all, uv_all, pos_all = [], [], []
        base = 0
        for s in model.submeshes:
            if s.material != mat:
                continue
            t = np.asarray(s.indices).reshape(-1, 3)
            uv = s.attrs['TEXCOORD_0'].astype(np.float64)
            pos = s.attrs['POSITION'][:, :3].astype(np.float64)
            cen = uv[t].mean(1) * [tw, th]
            keep = (cen[:, 0] > x0) & (cen[:, 0] < x1) & (cen[:, 1] > y0) & (cen[:, 1] < y1)
            tri_all.append(t[keep] + base)
            uv_all.append(uv)
            pos_all.append(pos)
            base += len(pos)
        tri, uv, pos = np.concatenate(tri_all), np.concatenate(uv_all), np.concatenate(pos_all)
        assert len(tri), 'Violet crest patch not found'
        a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
        n = np.cross(b - a, c - a).sum(0)
        n /= np.linalg.norm(n)
        e1 = np.cross([0, 1.0, 0], n)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(n, e1)
        used = np.unique(tri)
        c_sv = pos[used].mean(0)
        q = np.stack([(pos - c_sv) @ e1, (pos - c_sv) @ e2], 1)
        E = np.abs(q[used]).max() * 1.05
        S = int(np.ceil(2 * E / size_hint))
        plane_uv = np.stack([(q[:, 0] + E) / (2 * E), (E - q[:, 1]) / (2 * E)], 1)
        attr = np.concatenate([uv, np.zeros((len(uv), 1))], 1)
        UVr, _, Cr = Pj.rasterise(attr, attr, plane_uv, tri, S)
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
                rgb += tex[np.clip(iy + j - 1, 0, th - 1), np.clip(ix + i - 1, 0, tw - 1)] * (wx[..., i] * wy[..., j])[..., None]
        blur = rgb.copy()
        for axis in (0, 1):
            blur = (np.roll(blur, 2, axis) + 4 * np.roll(blur, 1, axis) + 6 * blur
                    + 4 * np.roll(blur, -1, axis) + np.roll(blur, -2, axis)) / 16
        rgb = np.clip(rgb + 0.6 * (rgb - blur), 0, 255)
        inside = Cr.astype(bool)
        if inside.any():
            mu = rgb[inside].mean(0)
            rgb = np.clip((rgb - mu) * METAL_GAIN + mu + METAL_LIFT, 0, 255)
        alpha = Cr.astype(np.float64)
        # patch triangles reach past the crest box in the Violet texture (tie above, black strap block below):
        # only samples inside the box belong to the crest
        alpha *= (px >= x0) & (px < x1) & (py >= y0) & (py < y1)
        if key is True or key == edition:      # Uva winter: shield on the patterned jacket; Naranja: whole gold badge
            # crest on a patterned panel: keep only what differs from the panel around it
            ring = alpha > 0
            border = ring & ~np.roll(ring, 6, 0) | ring & ~np.roll(ring, -6, 0) | ring & ~np.roll(ring, 6, 1) | ring & ~np.roll(ring, -6, 1)
            bg = np.median(rgb[border], 0)
            diff = np.abs(rgb - bg).max(-1)
            k = np.clip((diff - 40) / 40, 0, 1)
            # fill holes of the shield (its inner grey) by closing the keyed mask
            from W10C_build import dilate
            hard = k > 0.5
            closed = dilate(hard, 8)
            closed &= ~dilate(~dilate(hard, 8), 8)
            alpha *= np.maximum(k, closed.astype(float))
        return dict(alpha=alpha, rgb=rgb, c=c_sv, n=n, e1=e1, e2=e2, E=E, S=S,
                    triangles=int(len(tri)), width_m=float(2 * np.abs(q[used][:, 0]).max()),
                    height_m=float(2 * np.abs(q[used][:, 1]).max()))


# ------------------------------------------------------------------ the composite
class Outfit:
    def __init__(self, job, body, recipe, edition, slot, violet, report):
        self.za, self.out = Path(job['za_root']), Path(job['out'])
        self.body, self.recipe, self.edition, self.slot = body, RECIPES[recipe], edition, slot
        self.name = recipe
        self.sv = violet
        self.dest = slot_stem(body, slot)
        self.dest_dir = self.out / 'romfs' / Path(self.dest).parent
        self.dest_dir.mkdir(parents=True, exist_ok=True)
        self.r = report.setdefault(f'{body}/{slot}', {'recipe': recipe, 'edition': edition})
        self.tag = edition[0]          # u / n: private texture names

    # ---- geometry
    def load(self):
        rec = self.recipe
        self.lods = {}
        for lod in LODS:
            parts = []
            for src, mesh, mat, rule in rec['parts']:
                p = Part(self.za, stem(self.body, src), mesh, lod)
                p.src, p.mesh_name, p.out_mat, p.rule = src, mesh, mat, rule
                parts.append(p)
            skin = Part(self.za, stem(self.body, rec['skin'][0]), rec['skin'][1], lod)
            self.lods[lod] = (parts, skin)
        # stock texture masks per (source, material) used for the drop rules
        self.masks = {}
        for src, mesh, mat, rule in rec['parts']:
            if rule in ('drop_trousers', 'keep_shirt', 'collar_only'):
                st = stem(self.body, src)
                m = material_of(self.za, st, 'body')
                tx = {t['Name']: t['File'] for t in m['Textures']}
                lym = T.decode(tex_path(self.za, st, tx['LayerMaskMap']).read_bytes())[0]
                alb = T.decode(tex_path(self.za, st, tx['BaseColorMap']).read_bytes())[0]
                self.masks[src] = (lym, alb)

    def apply_rules(self):
        dropped = {}
        for lod, (parts, skin) in self.lods.items():
            for p in parts:
                if p.rule not in ('drop_trousers', 'keep_shirt', 'collar_only'):
                    continue
                lym, alb = self.masks[p.src]
                H, W = lym.shape[:2]
                cen_uv = p.uv[p.tri].mean(1)
                tx = np.clip((cen_uv[:, 0] * W).astype(int), 0, W - 1)
                ty = np.clip((cen_uv[:, 1] * H).astype(int), 0, H - 1)
                L = lym[ty, tx].astype(int)
                A = alb[ty, tx, :3].astype(int)
                y = p.pos[p.tri].mean(1)[:, 1]
                if p.rule == 'drop_trousers':
                    unl = L[:, :3].max(1) < 128
                    facing = unl & (A.mean(1) < 90) & (y < 0.95)
                    drop = (L[:, 0] > 127) | facing
                elif p.rule == 'collar_only':           # the shirt's own collar (stock layer B, at the neck)
                    x = p.pos[p.tri].mean(1)[:, 0]
                    drop = ~((L[:, 2] > 127) & (y > 1.22) & (np.abs(x) < 0.14))
                else:                                   # shirt only: no trousers, straps or strap hardware
                    drop = L[:, 2] <= 127
                p.tri = p.tri[~drop]
                dropped[f'{p.mesh_name}{lod}'] = int(drop.sum())
        self.r['dropped_triangles'] = dropped

    def overlay(self):
        """Tie: keep its stock weights; push it clear of the garment under it; for a vest outfit trim the part
        the vest covers (the tie runs under the vest, as in Violet)."""
        info = {}
        for lod, (parts, skin) in self.lods.items():
            under_p = [p for p in parts if not (p.rule or '').startswith('overlay')]
            for p in parts:
                if not (p.rule or '').startswith('overlay'):
                    continue
                pos = p.pos
                trees = []
                for q in under_p + [skin]:
                    trees.append(BVHTree.FromPolygons([Vector(v) for v in q.pos], q.tri.tolist(), all_triangles=True))
                trimmed = 0
                if p.rule == 'overlay_under':
                    # covered = a vest surface in front (+Z) of the vertex, below the collar. The vest set's mesh
                    # also holds the blouse the tie lies on: only layered (vest) triangles count, the blouse is
                    # unlayered in the stock layer mask
                    vest_trees = []
                    for q in under_p:
                        m = material_of(self.za, stem(self.body, q.src), q.material)
                        tx = {t['Name']: t['File'] for t in m['Textures']}
                        if 'ColorTableMap' not in tx:
                            continue
                        lym = T.decode(tex_path(self.za, stem(self.body, q.src), tx['LayerMaskMap']).read_bytes())[0]
                        H, W = lym.shape[:2]
                        c = q.uv[q.tri].mean(1)
                        L = lym[np.clip((c[:, 1] * H).astype(int), 0, H - 1), np.clip((c[:, 0] * W).astype(int), 0, W - 1)]
                        vt = q.tri[L[:, :3].max(1) >= 128]
                        if len(vt):
                            vest_trees.append(BVHTree.FromPolygons([Vector(v) for v in q.pos], vt.tolist(), all_triangles=True))
                    covered = np.zeros(len(pos), bool)
                    for i, v in enumerate(pos):
                        if v[1] > 1.25:
                            continue
                        for tr in vest_trees:
                            hit = tr.ray_cast(Vector(v) - Vector((0, 0, 0.004)), Vector((0, 0, 1)), 0.06)
                            if hit[0] is not None:
                                covered[i] = True
                                break
                    keep = ~covered[p.tri].all(1)
                    used0 = np.unique(p.tri)
                    cx = np.median(pos[used0, 0])
                    centre = covered & (np.abs(pos[:, 0] - cx) < 0.006)
                    if centre.any():            # the tie runs under the vest from its V-neck down: drop it all
                        ytop = pos[centre, 1].max()
                        keep &= pos[p.tri, 1].min(1) >= ytop - 0.002
                    trimmed = int((~keep).sum())
                    p.tri = p.tri[keep]
                used = np.unique(p.tri)
                need = np.zeros(len(pos))
                for i in used:
                    v = Vector(pos[i])
                    for tr in trees:
                        loc, nrm, _, _ = tr.find_nearest(v)
                        if loc is None:
                            continue
                        d = (v - loc).dot(nrm)
                        if (v - loc).length < 0.03 and d < TIE_CLEARANCE:
                            need[i] = max(need[i], TIE_CLEARANCE - d)
                off = np.zeros(len(pos))
                for i in used:
                    dd = np.linalg.norm(pos[used] - pos[i], axis=1)
                    off[i] = (need[used] * np.exp(-(dd / 0.012) ** 2)).max()
                pos[:, 2] += off
                p.set_pos(pos)
                info[f'{p.mesh_name}{lod}'] = {'max_push_m': round(float(off.max()), 4),
                                               'pushed_vertices': int((off > 1e-4).sum()),
                                               'trimmed_triangles': trimmed}
        self.r['overlay'] = info

    # ---- textures
    def materials_plan(self):
        """output material -> (source stem, source material, LOD0 parts using it)."""
        plan = {}
        parts, _ = self.lods['']
        for p in parts:
            st = stem(self.body, p.src)
            prev = plan.get(p.out_mat)
            if prev:
                assert prev[0] == st and prev[1] == p.material, f'{p.out_mat} mixes sources'
                prev[2].append(p)
            else:
                plan[p.out_mat] = (st, p.material, [p])
        return plan

    def recolour(self, out_mat, st, src_mat, parts, cache):
        m = material_of(self.za, st, src_mat)
        tx = {t['Name']: t['File'] for t in m['Textures']}
        ints = {p['Name']: p.get('Value', 0) for p in m['IntParams']}
        alb_b = tex_path(self.za, st, tx['BaseColorMap']).read_bytes()
        alb = T.decode(alb_b)[0].astype(np.float64)
        H, W = alb.shape[:2]
        plain = 'ColorTableMap' not in tx          # albedo-only Z-A material (e.g. V-Neck T-Shirt): no layers
        if plain:
            lym_b = pal_b = None
            lym = np.zeros((H, W, 4), np.uint8)
            pal = np.zeros((4, 64, 4), np.uint8)
        else:
            lym_b = tex_path(self.za, st, tx['LayerMaskMap']).read_bytes()
            pal_b = (Path(self.za) / Path(st).parent / tx['ColorTableMap']).read_bytes()
            lym = T.decode(lym_b)[0].copy()
            pal = T.decode(pal_b)[0].copy()
        assert lym.shape[:2] == (H, W), 'layer mask and albedo sizes differ'
        key = (st, src_mat, tuple(sorted(p.mesh_name for p in parts)), tuple(len(p.tri) for p in parts))
        if key not in cache:
            P = np.zeros((H, W, 3))
            C = np.zeros((H, W), bool)
            for p in parts:
                Pp, Cp = rasterise(p.pos, p.uv, p.tri, H, W)
                P[Cp] = Pp[Cp]
                C |= Cp
            cache[key] = (P, C, self.sv.project(P, C))
        P, C, (ys, xs, fi, uvs, dist) = cache[key]
        svc = self.sv.sample(self.edition, fi, uvs)
        far = dist > 0.05
        if out_mat == 'necktie':                 # the tie is one Violet colour; nothing on it is hardware
            tie = self.sv.sample_rect(self.edition, 'tie')
            svc[:] = tie
            far[:] = False
        Lstock = lym[ys, xs].astype(int)
        unl = Lstock[:, :3].max(1) < 128
        A = alb[ys, xs, :3]
        # unlayered stock pieces: small islands are hardware (keep stock look), large ones are cloth (straps)
        unl_img = np.zeros((H, W), bool)
        unl_img[ys[unl], xs[unl]] = True
        lab, n = WB.components(unl_img)
        sizes = np.bincount(lab.ravel(), minlength=n + 1)
        hardware = unl & (sizes[lab[ys, xs]] < 1500) & (out_mat != 'necktie')
        # colourless small pieces (Suspender strap-end tabs: stock leather tinted by the trmmt) are strap
        # cloth, not metal: they take the strap colour (Violet black), brass buckles keep their stock look
        tabs = 0
        for k in np.unique(lab[ys[hardware], xs[hardware]]):
            s = hardware & (lab[ys, xs] == k)
            a = A[s]
            sat = (a.max(1) - a.min(1)) / np.maximum(a.max(1), 1)
            if np.median(sat) < 0.15 and a.mean() > 110:
                hardware &= ~s
                tabs += int(s.sum())
        cloth = ~unl                    # stock layered cloth: re-layered by Violet colour clusters
        # cluster the Violet colours of matched cloth texels (Lab k-means, up to 6 candidate colours)
        lab_c = srgb_lab(svc)
        k_cent = self.kmeans(lab_c[cloth & ~far], 6)
        lbl = np.argmin(((lab_c[:, None] - k_cent[None]) ** 2).sum(-1), 1)
        glob = np.bincount(lbl[cloth & ~far], minlength=len(k_cent)) / max((cloth & ~far).sum(), 1)
        # native panels (UV islands): a panel takes one colour unless it is genuinely patterned.
        #   * a globally rare colour that holds >= 40 % of a panel wins it (collars, cuffs, trims);
        #   * else a majority of >= 60 % wins it (Violet details that only fall on part of a panel,
        #     e.g. Violet straps over the Z-A shirt, are dropped: the Z-A garment has its own);
        #   * else the panel keeps per-texel colours (houndstooth, plaid).
        isl_img = np.zeros((H, W), bool)
        isl_img[ys, xs] = True
        isl, ni = WB.components(isl_img)
        isl_t = isl[ys, xs]
        panels = {'single': 0, 'rare': 0, 'patterned': 0, 'print': 0}
        limg = np.full((H, W), -1)
        limg[ys, xs] = lbl
        nb_diff = np.zeros(len(ys), bool)               # texel whose 4-neighbourhood has another Violet colour
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            q = limg[np.clip(ys + dy, 0, H - 1), np.clip(xs + dx, 0, W - 1)]
            nb_diff |= (q >= 0) & (q != lbl)
        for k in np.unique(isl_t):
            s = isl_t == k
            good = s & ~far & cloth
            if good.sum() == 0:
                continue
            share = np.bincount(lbl[good], minlength=len(k_cent)) / good.sum()
            # a fabric print (Violet winter jacket): the minority colours are scattered in small motifs over
            # the panel (many colour edges per minority texel), unlike a Violet detail that covers one region
            minority = good & (lbl != int(share.argmax()))
            motifs = 0
            if minority.sum() >= 300 and share.max() < 0.92 and (nb_diff & minority).sum() / minority.sum() > 0.25:
                mimg = np.zeros((H, W), bool)
                mimg[ys[minority], xs[minority]] = True
                motifs = WB.components(mimg)[1]
            if motifs >= 10 and PER_TEXEL:    # many separate small motifs: a print, not one Violet detail (strap)
                lbl[s & far] = int(share.argmax())
                panels['print'] += 1
                continue
            rare = [j for j in range(len(k_cent)) if glob[j] < 0.10 and share[j] >= 0.40 and out_mat == 'body']
            if rare:
                top = max(rare, key=lambda j: share[j])
                panels['rare'] += 1
            elif share.max() >= 0.60:
                top = int(share.argmax())
                panels['single'] += 1
            elif PER_TEXEL:
                lbl[s & far] = int(share.argmax())
                panels['patterned'] += 1
                continue
            else:
                top = int(share.argmax())
                panels['single'] += 1
            lbl[s] = top
        # collar: shirt-coloured panels at the neck take the Violet collar colour (Z-A collars are open and
        # project onto the Violet shirt, Violet's own collar sits higher)
        targets = {}
        collar = self.sv.sample_rect(self.edition, 'collar') if out_mat == 'body' else None
        if collar is not None:
            light = int(np.argmax(k_cent[:, 0]))
            Pt = P[ys, xs]
            cid = len(k_cent)
            n_collar = 0
            for k in np.unique(isl_t):
                s = (isl_t == k) & cloth
                if s.sum() < 200:
                    continue
                if (lbl[s] == light).mean() > 0.6 and ((Pt[s, 1] > 1.22) & (np.abs(Pt[s, 0]) < 0.14)).mean() > 0.8:
                    lbl[s] = cid
                    n_collar += 1
            if n_collar and np.linalg.norm(srgb_lab(collar) - k_cent[light]) > 6:
                k_cent = np.vstack([k_cent, srgb_lab(collar)])
                targets[cid] = collar
            else:
                lbl[lbl == cid] = light
            panels['collar'] = n_collar
        cells = []
        # Z-A IkCharacter blends the mask layers R, G, B, then A (last, on top), each weighted by the material's
        # LayerMaskScale1-4. Stock scales differ per garment (Suspender body 1,0,1,0; Chino/Blazer/Shorts
        # 1,0,1,1; knit vest 1,1,1,1). The uniform mask uses R/G/B for its three colours and leaves A empty (the
        # base is the albedo itself); materials() writes the scales 1,1,1,0 to match (w10d-uva-01: A=255 under a
        # stock Scale4=1 painted the white base cell over the Chino trousers and the whole Winter blazer)
        newL = np.zeros((len(ys), 4), np.uint8)
        albl = lin(alb[..., :3])
        stock_cells = [ints.get(f'BaseColorIndex{i}', 1) for i in (1, 2, 3, 4)]
        top_rows = lambda c: lin(pal[0:2, (c - 1) * 2:(c - 1) * 2 + 2, :3].reshape(-1, 3).mean(0))  # noqa: E731
        shade_rows = lambda c: lin(pal[2:4, (c - 1) * 2:(c - 1) * 2 + 2, :3].reshape(-1, 3).mean(0))  # noqa: E731
        counts = np.bincount(lbl[cloth], minlength=len(k_cent))
        order = [k for k in np.argsort(-counts) if counts[k] > 0]
        extra = []
        for rank, k in enumerate(order):
            s = cloth & (lbl == k)
            target = targets.get(k, np.median(svc[s & ~far] if (s & ~far).any() else svc[s], 0))
            if rank >= 3:
                extra.append((s, target))
                continue
            ch = rank
            under = np.median(lin(A[s]), 0)
            need = lin(target) / np.maximum(under, 1e-3)
            boost = max(1.0, need.max() / 0.98)
            if boost > 1.0:                                   # target brighter than the stock fabric: lift albedo
                albl[ys[s], xs[s]] = np.clip(albl[ys[s], xs[s]] * boost, 0, 1)
            cell = np.clip(need / boost, 0, 1)
            ref = stock_cells[ch]
            shade = np.clip(cell * shade_rows(ref) / np.maximum(top_rows(ref), 1e-4), 0, 1)
            i = CELLS[ch] - 1
            pal[0:2, i * 2:i * 2 + 2, :3] = srgb(cell)
            pal[2:4, i * 2:i * 2 + 2, :3] = srgb(shade)
            newL[s, ch] = 255
            cells.append({'channel': 'RGB'[ch], 'cell': CELLS[ch], 'violet_srgb': [int(v) for v in target],
                          'cell_srgb': srgb(cell).tolist(), 'albedo_boost': round(float(boost), 3),
                          'texels': int(s.sum()), 'shade_reference_cell': int(ref)})
        # base (A-only) layer: white cell, stock shade ratio of the stock base cell
        ref = stock_cells[3]
        if plain:
            pal[:] = 255
        i = CELLS[3] - 1
        pal[0:2, i * 2:i * 2 + 2, :3] = 255
        pal[2:4, i * 2:i * 2 + 2, :3] = srgb(np.clip(shade_rows(ref) / np.maximum(top_rows(ref), 1e-4), 0, 1))
        # hardware keeps its stock look. Where the stock material colours its hardware through layer A
        # (LayerMaskScale4 > 0: Blazer buttons, Chino rivets) the stock tint is the garment's contrast choice
        # (its trmtr default is Blazer cell 9 = green, which showed as green cuff buttons in w10d-uva-01); the
        # first neutral (metal-like) contrast choice of the garment's own variation list is folded into the
        # albedo instead. Where layer A is off (Suspender buckles) the stock look is the albedo itself.
        floats = {p['Name']: p.get('Value', 0.0) for p in m.get('FloatParams', [])}
        hw_cell = None
        if floats.get('LayerMaskScale4', 0.0) > 0 and hardware.any():
            hw_cell = self.neutral_contrast(st, src_mat, top_rows, ref)
            albl[ys[hardware], xs[hardware]] = np.clip(albl[ys[hardware], xs[hardware]] * top_rows(hw_cell), 0, 1)

        def paint(s, target):            # A-only: Violet colour in the albedo, Z-A fabric detail kept
            Ls = lin(A[s]).mean(-1)
            want = np.maximum(lin(target), lin([20, 19, 23]))
            albl[ys[s], xs[s]] = np.clip(want[None] * (Ls / max(Ls.mean(), 1e-4))[:, None], 0, 1)
            newL[s, :3] = 0
        for s, target in extra:          # 4th+ colours of the material
            paint(s, target)
        straps = unl & ~hardware         # stock unlayered cloth (straps, the vest's blouse ...)
        # Suspender strap-end tabs: small layered panels at the strap feet (torso, just above the waist)
        tabmask = np.zeros(len(ys), bool)
        if out_mat == 'body' and self.sv.sample_rect(self.edition, 'strap') is not None:
            Pt = P[ys, xs]
            for k in np.unique(isl_t):
                s = (isl_t == k) & cloth
                if 0 < s.sum() < 4000 and Pt[s, 1].mean() < 1.02 and np.abs(Pt[s, 0]).mean() < 0.25:
                    tabmask |= s
            straps |= tabmask
            newL[tabmask] = [0, 0, 0, 0]
        tabs += int(tabmask.sum())
        lab_t = lab[ys, xs]
        for k in np.unique(lab_t[straps]):
            s = straps & (lab_t == k)
            strap = self.sv.sample_rect(self.edition, 'strap') if out_mat == 'body' else None
            paint(s, strap if strap is not None else np.median(svc[s & ~far] if (s & ~far).any() else svc[s], 0))
        lymo = lym.copy()
        lymo[..., :3][~C] = 0
        lymo[..., 3] = 0                 # layer A unused (scale 0 too): no stock A left outside the garment
        lymo[ys, xs] = newL
        # gutters (6 texels) so lower mips keep each panel's colour: copy the nearest covered texel outward
        fill = C.copy()
        for _ in range(6):
            ring = ~fill & WB.dilate(fill, 1)
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                src = np.roll(np.roll(fill, dy, 0), dx, 1) & ring
                lymo[src] = np.roll(np.roll(lymo, dy, 0), dx, 1)[src]
                albl[src] = np.roll(np.roll(albl, dy, 0), dx, 1)[src]
                ring &= ~src
                fill |= src
        info_extra = [[int(v) for v in t] for _, t in extra]
        self.r.setdefault('materials', {})[out_mat] = {'source': f'{st}:{src_mat}', 'layers': cells,
                                                        'panels': panels, 'extra_albedo_colours': info_extra,
                                                        'hardware_texels': int(hardware.sum()), 'tab_texels': tabs,
                                                        'hardware_cell': hw_cell,
                                                        'stock_layer_scales': [floats.get(f'LayerMaskScale{i}', 0.0) for i in (1, 2, 3, 4)],
                                                        'strap_texels': int(straps.sum()),
                                                        'unmatched_texels': int(far.sum()), 'texels': int(len(ys))}
        return dict(m=m, alb=albl, lym=lymo, pal=pal, plain=plain, alb_b=alb_b, lym_b=lym_b, pal_b=pal_b, C=C, P=P, H=H, W=W)

    def neutral_contrast(self, st, src_mat, top_rows, fallback):
        """First low-saturation BaseColorIndex4 choice of the garment's own 'normal' mode (stock palette)."""
        choices = []
        try:
            for mode in zt.read_trmmt(str(self.za / (st + '.trmmt'))):
                if mode['name'] != 'normal':
                    continue
                for mats in mode['groups'].values():
                    choices += mats.get(src_mat, {}).get('BaseColorIndex4', [])
        except (OSError, ValueError):
            choices = []
        for c in choices:
            if not 1 <= c < CELLS[0]:
                continue
            rgb = srgb(top_rows(c)).astype(float)
            if (rgb.max() - rgb.min()) / max(rgb.max(), 1) < 0.15:
                return int(c)
        return int(fallback)

    @staticmethod
    def kmeans(pts, k, iters=25):
        if len(pts) == 0:
            return np.zeros((1, 3))
        rng = np.random.default_rng(7)
        sub = pts[rng.choice(len(pts), min(len(pts), 40000), replace=False)]
        cent = [np.median(sub, 0)]
        while len(cent) < k:
            d = np.min(((sub[:, None] - np.array(cent)[None]) ** 2).sum(-1), 1)
            if d.max() < 12 ** 2:
                break
            cent.append(sub[d.argmax()])
        cent = np.array(cent)
        for _ in range(iters):
            lab = np.argmin(((sub[:, None] - cent[None]) ** 2).sum(-1), 1)
            cent = np.array([np.median(sub[lab == j], 0) if (lab == j).any() else cent[j] for j in range(len(cent))])
        # merge near-equal clusters and drop slivers (< 0.3 %) into their nearest neighbour
        lab = np.argmin(((sub[:, None] - cent[None]) ** 2).sum(-1), 1)
        share = np.bincount(lab, minlength=len(cent)) / len(sub)
        keep = [j for j in range(len(cent)) if share[j] >= 0.003]
        out = []
        for j in sorted(keep, key=lambda j: -share[j]):
            if all(np.linalg.norm(cent[j] - o) > 10 for o in out):
                out.append(cent[j])
        return np.array(out)

    def crest(self, tex):
        """Violet crest into the 2x albedo of the crest material, A-only (exact colour)."""
        cr = self.sv.crest(self.edition)
        H2, W2 = tex['H'] * 2, tex['W'] * 2
        parts = self.lods[''][0]
        P = np.zeros((H2, W2, 3))
        C = np.zeros((H2, W2), bool)
        for p in parts:
            if p.out_mat != CREST_ON[self.recipe['season']]:
                continue
            Pp, Cp = rasterise(p.pos, p.uv, p.tri, H2, W2)
            P[Cp] = Pp[Cp]
            C |= Cp
        # anchor: Z-A surface point nearest the Violet crest centre, on a texel facing like the patch
        ys, xs = np.nonzero(C)
        d = np.linalg.norm(P[ys, xs] - cr['c'], axis=1)
        j = d.argmin()
        c_za = P[ys[j], xs[j]]
        # local normal from the texel neighbourhood
        lab2, _ = WB.components(C & (np.linalg.norm(P - c_za, axis=-1) < 0.06))
        near = lab2 == lab2[ys[j], xs[j]]          # the anchor's own panel only (not straps or other layers)
        gx = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) / 2
        gy = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) / 2
        e1, e2, E, S = cr['e1'], cr['e2'], cr['E'], cr['S']
        subs = [(-0.375 + 0.25 * i, -0.375 + 0.25 * k) for i in range(4) for k in range(4)]
        ys, xs = np.nonzero(near)
        okx = (C[ys, (xs + 1) % W2] & C[ys, xs - 1]).astype(float)
        oky = (C[(ys + 1) % H2, xs] & C[ys - 1, xs]).astype(float)
        # only texels close to the patch plane (no bleed onto the back of a sleeve or the torso side)
        plane = np.abs((P[ys, xs] - c_za) @ cr['n']) < 0.012
        acc_a = np.zeros(len(ys))
        acc_c = np.zeros((len(ys), 3))
        for dx, dy in subs:
            p = P[ys, xs] + gx[ys, xs] * (dx * okx)[:, None] + gy[ys, xs] * (dy * oky)[:, None] - c_za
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
        col = np.zeros((len(ys), 3))
        col[hit] = acc_c[hit] / acc_a[hit][:, None]
        # 2x albedo and mask
        albl = WB.upsample2(tex['alb'])
        lym2 = np.repeat(np.repeat(tex['lym'], 2, 0), 2, 1)
        sel = a > 0.004
        yy, xx, aa = ys[sel], xs[sel], a[sel][:, None]
        albl[yy, xx] = albl[yy, xx] * (1 - aa) + lin(col[sel]) * aa
        for ch in range(3):
            lym2[yy, xx, ch] = (lym2[yy, xx, ch] * (1 - aa[:, 0])).astype(np.uint8)
        tex['alb'], tex['lym'], tex['H'], tex['W'] = albl, lym2, H2, W2
        self.r['crest'] = {'violet_center_m': [round(float(v), 4) for v in cr['c']],
                           'za_center_m': [round(float(v), 4) for v in c_za],
                           'anchor_distance_m': round(float(d[j]), 4), 'violet_patch_triangles': cr['triangles'],
                           'width_m': round(cr['width_m'], 4), 'height_m': round(cr['height_m'], 4),
                           'texels_2x': int((a > 0.5).sum())}

    def write_textures(self, out_mat, tex):
        name = Path(self.dest).name
        files = {k: f'{name}_{self.tag}{out_mat}_{k}.bntx' for k in ('alb', 'lym', 'pal')}
        H, W = tex['H'], tex['W']
        alb8 = np.concatenate([srgb(tex['alb']), np.full((H, W, 1), 255)], -1).astype(np.uint8)
        same = T.decode(tex['alb_b'])[0].shape[:2] == (H, W)
        raw = {'alb': (T.encode_into if same else T.encode_resized)(alb8, tex['alb_b'])}
        if tex['plain']:
            files = {'alb': files['alb']}
        else:
            raw['lym'] = (T.encode_into if T.decode(tex['lym_b'])[0].shape[:2] == (H, W) else T.encode_resized)(tex['lym'], tex['lym_b'])
            raw['pal'] = T.encode_into(tex['pal'], tex['pal_b'])
        for k, b in raw.items():
            (self.dest_dir / files[k]).write_bytes(b)
        T.png(alb8, self.out / f'{self.body}_{self.slot}_{out_mat}_alb.png')
        lv = tex['lym'].copy()
        lv[..., 3] = 255
        T.png(lv, self.out / f'{self.body}_{self.slot}_{out_mat}_lym.png')
        return files

    # ---- assembly
    def materials(self, tex_files, plan):
        rec = self.recipe
        mats = []
        for out_mat, (st, src_mat, _) in plan.items():
            m = json.loads(json.dumps(material_of(self.za, st, src_mat)))
            m['Name'] = out_mat
            folder = Path(st).parent.name
            for t in m['Textures']:
                if '/' not in t['File']:
                    t['File'] = f'../{folder}/{t["File"]}'
                key = {'BaseColorMap': 'alb', 'LayerMaskMap': 'lym', 'ColorTableMap': 'pal'}.get(t['Name'])
                if key and key in tex_files[out_mat]:
                    t['File'] = tex_files[out_mat][key]
            ints = {p['Name']: p for p in m['IntParams']}
            if 'lym' in tex_files[out_mat]:
                for i, c in enumerate(CELLS, 1):
                    if f'BaseColorIndex{i}' in ints:
                        ints[f'BaseColorIndex{i}']['Value'] = c
                    else:
                        m['IntParams'].append({'Name': f'BaseColorIndex{i}', 'Value': c})
                # layer weights: R, G, B on (uniform colours 29-31), A off (base = albedo), whatever the stock
                # garment used (see recolour)
                fl = {p['Name']: p for p in m.setdefault('FloatParams', [])}
                for i, s in zip((1, 2, 3, 4), LAYER_SCALES):
                    if f'LayerMaskScale{i}' in fl:
                        fl[f'LayerMaskScale{i}']['Value'] = s
                    else:
                        m['FloatParams'].append({'Name': f'LayerMaskScale{i}', 'Value': s})
            self.r.setdefault('layer_scales', {})[out_mat] = [
                next(p.get('Value', 0.0) for p in m['FloatParams'] if p['Name'] == f'LayerMaskScale{i}')
                for i in (1, 2, 3, 4)] if 'lym' in tex_files[out_mat] else None
            mats.append(m)
        sst = stem(self.body, rec['skin'][0])
        sk = json.loads(json.dumps(material_of(self.za, sst, 'upperbody_skin')))
        for t in sk['Textures']:
            if '/' not in t['File']:
                t['File'] = f'../{Path(sst).parent.name}/{t["File"]}'
        mats.insert(0, sk)
        base = fb(self.za / (slot_stem(self.body, self.slot) + '.trmtr'))
        base['Materials'] = mats
        names = [Path(self.dest).name + '.trmtr']
        for st in zt.read_trmmt(str(self.za / (slot_stem(self.body, self.slot) + '.trmmt'))):
            names += [Path(p).name for p in st['trmtr']]
        for n in sorted(set(names)):
            fb_write(base, 'trmtr', self.dest_dir / n)
        self.r['material_files'] = sorted(set(names))
        self.r['material_names'] = [m['Name'] for m in mats]

    def meshes(self):
        name = Path(self.dest).name
        bounds = None
        for lod, (parts, skin) in self.lods.items():
            first = parts[0]
            body = json.loads(json.dumps(first.mesh))
            body['Name'] = 'drs_body_mesh_shape' + lod
            decl = json.dumps(first.mesh['vertexDeclaration'])
            vbs, idx, mparts, used_pos = [], [], [], []
            nverts = 0
            weights = {}
            for p in parts:
                assert json.dumps(p.mesh['vertexDeclaration']) == decl, f'{p.mesh_name}: vertex layout differs'
                for w in p.mesh['boneWeight']:
                    weights.setdefault(w.get('RigIndex', 0), dict(w))
                if not len(p.tri):
                    continue
                part = dict(first.parts[0])
                part.update(indexCount=int(p.tri.size), indexOffset=int(sum(len(i) for i in idx)),
                            MaterialName=p.out_mat, vertexDeclarationIndex=0)
                mparts.append(part)
                idx.append((p.tri + nverts).ravel())
                vbs.append(p.vb)
                used_pos.append(p.pos[np.unique(p.tri)])
                nverts += len(p.vb)
            assert nverts < 65536
            # boneWeight: every joint any part references (BLEND_INDEX are global rig indices)
            body['boneWeight'] = [weights[k] for k in sorted(weights)]
            body['meshParts'] = mparts
            allp = np.concatenate(used_pos)
            lo, hi = allp.min(0), allp.max(0)
            body['boundingBox'] = {'MinBound': dict(zip('XYZ', map(float, lo))), 'MaxBound': dict(zip('XYZ', map(float, hi)))}
            c = (lo + hi) / 2
            body['clipSphere'] = {'X': float(c[0]), 'Y': float(c[1]), 'Z': float(c[2]),
                                  'Radius': float(np.linalg.norm(allp - c, axis=1).max())}
            sk = json.loads(json.dumps(skin.mesh))
            sk['Name'] = 'drs_upperbodyskin_mesh_shape' + lod
            sm = {k: v for k, v in first.sm.items() if k not in ('Meshes', 'bufferFilePath')}
            sm['Meshes'] = [sk, body]
            sm['bufferFilePath'] = name + lod + '.trmbf'
            sb = {k: v for k, v in first.sb.items() if k != 'TRMeshBuffers'}
            skb = json.loads(json.dumps(skin.sb['TRMeshBuffers'][skin.i]))
            bb = json.loads(json.dumps(first.sb['TRMeshBuffers'][first.i]))
            bb['VertexBuffer'][0]['Bytes'] = list(np.concatenate(vbs).tobytes())
            bb['IndexBuffer'][0]['Bytes'] = list(np.concatenate(idx).astype('<u2').tobytes())
            sb['TRMeshBuffers'] = [skb, bb]
            fb_write(sm, 'trmsh', self.dest_dir / (name + lod + '.trmsh'))
            fb_write(sb, 'trmbf', self.dest_dir / (name + lod + '.trmbf'))
            spos = skin.pos
            allp = np.concatenate([allp, spos])
            if lod == '':
                bounds = (allp.min(0), allp.max(0), allp)
            self.r.setdefault('mesh', {})[lod or 'lod0'] = {'vertices': nverts, 'parts': [(m['MaterialName'], m['indexCount'] // 3) for m in mparts],
                                                         'joints': len(body['boneWeight'])}
        lo, hi, allp = bounds
        mdl = fb(self.za / (slot_stem(self.body, self.slot) + '.trmdl'))
        skel = self.recipe['skel']
        if skel:
            mdl['Skeleton'] = {'PathName': name + '.trskl'}
            (self.dest_dir / (name + '.trskl')).write_bytes((self.za / (stem(self.body, skel) + '.trskl')).read_bytes())
        else:
            mdl.pop('Skeleton', None)
        mdl['Bounds'] = {'MinBound': dict(zip('XYZ', map(float, lo))), 'MaxBound': dict(zip('XYZ', map(float, hi)))}
        c = (lo + hi) / 2
        mdl['Field_06'] = {'X': float(c[0]), 'Y': float(c[1]), 'Z': float(c[2]), 'W': float(np.linalg.norm(allp - c, axis=1).max())}
        fb_write(mdl, 'trmdl', self.dest_dir / (name + '.trmdl'))
        self.r['skeleton'] = (name + '.trskl') if skel else None

    def posed_check(self):
        """Tie clearance against the rest of the garment in bind and arms-down poses (in-game preview pose)."""
        parts, _ = self.lods['']
        tie = [p for p in parts if p.out_mat == 'necktie']
        if not tie:
            return
        ibp = PO.rest_world(str(self.za))[0]
        rig_t, bw_t = tie[0].vb[:, 36:40].astype(np.int64), tie[0].vb[:, 40:48].copy().view('<u2').reshape(-1, 4) / 65535.0
        others = [p for p in parts if p.out_mat != 'necktie']
        res = {}
        for name, ang in PO.POSES.items():
            mats = PO.pose_mats(str(self.za), ang)
            tv = np.unique(tie[0].tri)
            tp = PO.skin(tie[0].pos, rig_t, bw_t, ibp, mats)[tv]
            worst = []
            for q in others:
                qp = PO.skin(q.pos, q.vb[:, 36:40].astype(np.int64), q.vb[:, 40:48].copy().view('<u2').reshape(-1, 4) / 65535.0, ibp, mats)
                d = PO.signed_clearance(tp, qp, q.tri, reach=0.02)
                worst.append(d)
            d = np.nanmin(np.stack(worst), 0) if worst else np.array([np.nan])
            joints = sorted(set(rig_t[tv][bw_t[tv] > 0].tolist()))
            res[name] = {'tie_vertices': int(len(tv)), 'behind_garment': int(np.nansum(d < 0)),
                         'min_clearance_m': None if np.all(np.isnan(d)) else round(float(np.nanmin(d)), 4)}
        res['tie_joints'] = joints
        self.r['tie_posed'] = res

    def run(self, cache):
        self.load()
        self.apply_rules()
        self.overlay()
        plan = self.materials_plan()
        tex_files = {}
        for out_mat, (st, src_mat, parts) in plan.items():
            tex = self.recolour(out_mat, st, src_mat, parts, cache)
            if out_mat == CREST_ON[self.recipe['season']]:
                self.crest(tex)
            tex_files[out_mat] = self.write_textures(out_mat, tex)
        self.materials(tex_files, plan)
        self.meshes()
        self.posed_check()


def main(job_path):
    job = json.loads(Path(job_path).read_text(encoding='utf-8'))
    out = Path(job['out'])
    out.mkdir(parents=True, exist_ok=True)
    report = {}
    by_body_season = {}
    for body in job.get('bodies', ['p1', 'p2']):
        caches = {}
        for o in job['outfits']:
            season = RECIPES[o['recipe']]['season']
            key = (body, season)
            if key not in by_body_season:
                by_body_season.clear()                     # keep one Violet model in memory
                by_body_season[key] = Violet(job['sv_root'], body, season)
            cache = caches.setdefault((season, o['recipe']), {})
            Outfit(job, body, o['recipe'], o['edition'], o['slot'], by_body_season[key], report).run(cache)
            print(body, o, 'done', flush=True)
    (out / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1])
