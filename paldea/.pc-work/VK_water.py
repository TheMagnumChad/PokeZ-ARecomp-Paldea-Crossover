"""VK: textures for the 881 glass water tank (w18-vk-881-03).

  water_alb / water_rare_alb (2048, atlas UVs of the inner water body = the window + margin triangles):
      below the level: depth gradient (light teal near the surface -> deep blue at the bottom), soft caustic
      bands, darker toward the window rims (AO); a bright meniscus line at the level; above it the 'air' part of
      the tank (pale, slightly darker back wall). Painted in the rest pose; the layer is skinned to the slosh
      joint, so the level line tilts with the water.
  bubbles (512 tile, RGBA): alpha-tested rings + highlight dots (IkCharacterTransparent + alpha test, as 881's
      own body_a_01 / Munna); tiled around the tank by the bubble layer's own UVs, scrolled upward by .tracm.
  water_nrm: VJ's 256 tiling ripple normal (reused, scrolled as in -02).
Run: D:/Games/Paldea/tools/vj-uv/venv/Scripts/python.exe -I VK_water.py
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
import VJ_tex as VT
import VJ_atlas as VA

OUT = Path(r'D:\Games\Paldea\temp\vk')
TEX = OUT / 'tex'
TOP = np.array((140, 222, 236)) / 255.0      # just under the surface
DEEP = np.array((22, 84, 150)) / 255.0       # bottom of the tank
AIR = np.array((196, 226, 232)) / 255.0      # empty part above the level
MENISCUS = np.array((236, 250, 252)) / 255.0
BUB_RES = 512


def paint_water(T, tank, rare_tint):
    sel = np.isin(T.tri, np.where(tank['inner'])[0])
    pos, nrm = T.pos[sel], T.nrm[sel]
    level = float(tank['level'])
    y = pos[:, 1]
    lo = np.percentile(y, 2)
    depth = np.clip((level - y) / max(level - lo, 1e-3), 0, 1)
    lin = VT.srgb_to_lin
    c = lin(TOP)[None] * (1 - depth[:, None] ** 0.8) + lin(DEEP)[None] * depth[:, None] ** 0.8
    # caustic bands (two crossed low-frequency waves in tank space), only under water
    ph = 9.0 * pos[:, 0] + 5.0 * pos[:, 2] + 3.0 * np.sin(4.0 * pos[:, 1])
    ph2 = -6.0 * pos[:, 0] + 8.0 * pos[:, 2]
    caus = np.clip(np.sin(ph) * np.sin(ph2), 0, 1) ** 3
    c = c * (1 + 0.18 * caus[:, None] * (1 - depth[:, None]))
    air = y > level
    c[air] = lin(AIR)[None] * (0.92 + 0.08 * np.clip(nrm[air, 1], 0, 1))[:, None]
    band = np.clip(1 - np.abs(y - level) / 0.018, 0, 1)
    c = c * (1 - band[:, None]) + lin(MENISCUS)[None] * band[:, None]
    c = c * rare_tint[None]
    vals = np.zeros((T.n, 3))
    vals[sel] = VT.lin_to_srgb(c)
    img = T.image(vals)
    mask = np.zeros_like(T.mask)
    mask[T.yx[0][sel], T.yx[1][sel]] = True
    img = VA.dilate(img, mask, steps=24)
    return img, int(sel.sum())


def bubble_tile(seed=11):
    rng = np.random.default_rng(seed)
    n = BUB_RES
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    rgb = np.ones((n, n, 3))
    a = np.zeros((n, n))
    cnt = 0
    for _ in range(40):
        r = float(rng.choice([8, 11, 14, 18, 24], p=[0.3, 0.27, 0.2, 0.15, 0.08]))
        cx, cy = rng.uniform(0, n, 2)
        dx = (xx - cx + n / 2) % n - n / 2                  # tiling distance
        dy = (yy - cy + n / 2) % n - n / 2
        d = np.sqrt(dx * dx + dy * dy)
        ring = np.clip(1 - np.abs(d - (r - 2.2)) / 2.2, 0, 1)
        hl = np.clip(1 - np.hypot(dx + r * 0.38, dy + r * 0.38) / (r * 0.28), 0, 1)
        v = np.maximum(ring, hl)
        a = np.maximum(a, v)
        cnt += 1
    col = np.array((226, 246, 250)) / 255.0
    rgb[:] = col
    img = np.dstack([rgb, a])
    return img, cnt


def main():
    TEX.mkdir(parents=True, exist_ok=True)
    tank = np.load(OUT / 'vk-tank.npz')
    VT.CACHE = Path(r'D:\Games\Paldea\temp\vj\cache')
    mesh, N = VT.load_mesh()
    T = VT.Texels(VT.RES, mesh, N)
    lab = np.load(VT.CACHE / 'labels2048.npz')
    teal = VT.role('teal_shell')
    tint = VT.srgb_to_lin(lab['flat_r'][teal]) / np.maximum(VT.srgb_to_lin(lab['flat'][teal]), 1e-4)
    rep = {}
    for tag, rt in (('water_alb', np.ones(3)), ('water_rare_alb', tint)):
        img, n = paint_water(T, tank, rt)
        Image.fromarray((np.dstack([img, np.ones(img.shape[:2])]) * 255 + 0.5).astype(np.uint8), 'RGBA').save(TEX / (tag + '.png'))
        rep[tag] = n
    b, cnt = bubble_tile()
    Image.fromarray((np.clip(b, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(TEX / 'bubbles.png')
    rep['bubbles'] = cnt
    rep['bubble_alpha_cover_pct'] = round(float((b[..., 3] > 0.5).mean() * 100), 2)
    shutil.copyfile(Path(r'D:\Games\Paldea\temp\vj\tex\water_nrm.png'), TEX / 'water_nrm.png')
    rep['rare_tint'] = tint.round(3).tolist()
    (OUT / 'vk-water-report.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps(rep))


if __name__ == '__main__':
    main()
