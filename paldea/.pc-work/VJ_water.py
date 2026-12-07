"""VJ phase 2: Rushing Currents' light-blue shell plates become a water tank (user design request 2026-12-02).

v1 (this file + VJ_build.py --water -> stage w18-vj-881-02):
  - the teal-plate triangles (majority teal texels of VJ_tex's region map) become their own mesh part
    'water_tank' (same vertices/triangles; a material split only);
  - water_tank uses the 881 body shader (IkCharacter, proven on 881) with its own maps:
      water_alb   2048, same atlas UVs: water colour gradient by world height (lighter top, deeper bottom),
                  a thin water-level line with a paler air band above it, the shell spots redrawn as bubbles
                  (soft fill, darker rim, highlight); plate border lines kept so the split is invisible;
      water_nrm   256 seamless tiling ripple/caustic normal, sampled with UVScaleOffsetNormal (x8) and scrolled
                  by a material curve added to each 881 .tracm (stock mechanism: per-motion MaterialAnimation
                  UVScaleOffset tracks, e.g. Z-A Dewpider/881's own eye tracks), plus white specular mask and a
                  high specular so it reads as glossy glass over water.
  - stock glass/water survey (Z-A + SV trmtr, D:/Games/Paldea/temp/vj/survey.json): Z-A
    IkCharacterTransparentInner (27 materials, RefractionMode Thin) is the transparent-body shader; Dewpider
    pm0751 body_a_01 (its water bubble) is the closest match and is the v2 candidate (true see-through glass
    over an inset water layer), not used in v1 because transparency would need hidden inner geometry.
Outputs: tex/water_alb.png, tex/water_rare_alb.png, tex/water_nrm.png, vj-water.npy (per triangle).
Run: D:/Games/Paldea/tools/vj-uv/venv/Scripts/python.exe -I VJ_water.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
import VJ_tex as V
import VJ_atlas as VA

OUT = V.OUT
TEX = V.TEX
TOP = (150, 226, 236)        # surface water (teal design colour, lightened)
DEEP = (28, 96, 152)         # deep water
AIR = (205, 238, 243)        # air gap above the water level
LEVEL_Q = 0.86               # water level at this height quantile of the tank surface
BUBBLE_FILL = (222, 246, 250)
NRM_TILE = 256


def water_triangles(T2, L2, ntri, P, tri):
    teal = V.role('teal_shell')
    cnt = np.bincount(T2.tri, minlength=ntri).astype(float)
    tc = np.bincount(T2.tri, weights=(L2 == teal).astype(float), minlength=ntri)
    frac = np.where(cnt > 0, tc / np.maximum(cnt, 1), np.nan)
    cen = P[tri].mean(1)
    have = ~np.isnan(frac)
    _, j = cKDTree(cen[have]).query(cen[~have])
    frac[~have] = frac[have][j]
    return frac > 0.5


def paint(T2, base_img, lab, col_top, col_deep, col_air, bubble, ao2):
    teal = V.role('teal_shell')
    m = lab['L2'] == teal
    y = T2.pos[:, 1]
    yw = y[m]
    y0, y1 = np.percentile(yw, 1), np.percentile(yw, 99.5)
    level = np.quantile(yw, LEVEL_Q)
    h = np.clip((y - y0) / max(y1 - y0, 1e-6), 0, 1)
    s = h * h * (3 - 2 * h)
    lin = lambda c: V.srgb_to_lin(np.array(c, float) / 255.0)
    c = lin(col_deep)[None] * (1 - s[:, None]) + lin(col_top)[None] * s[:, None]
    tex = 1.0 / 158.6
    above = np.clip((y - level) / tex + 0.5, 0, 1)[:, None]
    c = c * (1 - above) + lin(col_air)[None] * above
    line = np.clip(1.0 - np.abs(y - level) / (1.2 * tex), 0, 1)[:, None]
    c = c * (1 - 0.8 * line) + lin((245, 252, 253))[None] * 0.8 * line
    # bubbles: soft fill, darker rim, highlight towards the top
    discs = lab['discs']
    if len(discs):
        tree = cKDTree(T2.pos)
        rim = lin(col_deep) * 0.8
        for row in discs:
            cen, n, r = row[:3], row[3:6], row[6]
            ids = np.asarray(tree.query_ball_point(cen, r + 2 * tex), np.int64)
            if not len(ids):
                continue
            ids = ids[(T2.nrm[ids] @ n) > 0.5]
            d = np.linalg.norm(T2.pos[ids] - cen, axis=1)
            inside = np.clip((r - d) / tex + 0.5, 0, 1)[:, None]
            ring = np.clip(1 - np.abs(d - r) / (0.9 * tex), 0, 1)[:, None]
            hl_c = cen + np.array([0, 0.45 * r, 0]) - 0.2 * r * np.cross(n, [0, 1, 0])
            hl = np.clip((0.28 * r - np.linalg.norm(T2.pos[ids] - hl_c, axis=1)) / tex + 0.5, 0, 1)[:, None]
            cc = c[ids]
            cc = cc * (1 - 0.55 * inside) + lin(bubble) * 0.55 * inside
            cc = cc * (1 - 0.7 * ring) + rim * 0.7 * ring
            cc = cc * (1 - hl) + lin((255, 255, 255)) * hl
            c[ids] = cc
    c = c * (0.86 + 0.14 * ao2[:, None])
    w = (m * (1 - lab['seam_a']))[:, None]
    base = V.srgb_to_lin(base_img[T2.yx][:, :3] / 255.0)
    out = base * (1 - w) + c * w
    img = base_img[..., :3].astype(np.float32) / 255.0
    img[T2.yx] = V.lin_to_srgb(out)
    return VA.dilate(img, T2.mask, steps=24)


def ripple_normal(n=NRM_TILE, seed=3):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n] / n
    hgt = np.zeros((n, n))
    for _ in range(14):
        kx, ky = rng.integers(-6, 7, 2)
        if kx == 0 and ky == 0:
            continue
        a = 1.0 / np.hypot(kx, ky) ** 1.2
        ph = rng.uniform(0, 2 * np.pi)
        hgt += a * np.sin(2 * np.pi * (kx * xx + ky * yy) + ph)
    hgt = np.abs(hgt) ** 0.8                     # sharper crests, caustic-like
    gx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * n / 2
    gy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * n / 2
    k = 0.035
    nx, ny = -k * gx, k * gy
    nz = np.ones_like(nx)
    l = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    return np.dstack([nx / l, ny / l, nz / l]) * 0.5 + 0.5


def main():
    mesh, N = V.load_mesh()
    T2 = V.Texels(V.RES, mesh, N)
    lab = dict(np.load(V.CACHE / 'labels2048.npz'))
    water = water_triangles(T2, lab['L2'], len(mesh['tri']), mesh['P'], mesh['tri'])
    np.save(OUT / 'vj-water.npy', water)
    for tag, src, pal in (('water_alb', 'alb.png', 'flat'), ('water_rare_alb', 'rare_alb.png', 'flat_r')):
        base = np.asarray(Image.open(TEX / src).convert('RGBA')).astype(np.float32)
        if pal == 'flat':
            top, deep, air = TOP, DEEP, AIR
        else:
            t = lab['flat_r'][V.role('teal_shell')] * 255
            top = tuple(np.clip(t * 0.75 + 255 * 0.25, 0, 255))
            deep = tuple(t * 0.42)
            air = tuple(np.clip(t * 0.4 + 255 * 0.6, 0, 255))
        img = paint(T2, base, lab, top, deep, air, BUBBLE_FILL, lab['ao2'])
        Image.fromarray((np.dstack([img, np.ones(img.shape[:2])]) * 255 + 0.5).astype(np.uint8), 'RGBA').save(TEX / (tag + '.png'))
    nrm = ripple_normal()
    Image.fromarray((nrm * 255 + 0.5).astype(np.uint8), 'RGB').save(TEX / 'water_nrm.png')
    rep = {'water_tris': int(water.sum()), 'tris': int(len(water)),
           'water_area_pct': round(float(100 * np.mean(lab['L2'] == V.role('teal_shell'))), 2),
           'bubbles': int(len(lab['discs']))}
    (OUT / 'vj-water-report.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(rep)


if __name__ == '__main__':
    main()
