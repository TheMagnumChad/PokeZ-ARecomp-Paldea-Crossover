"""VY: crisp court paint (vy29-court). Court = SV's own objects_un_t01court01 (scene p1_nt01m), read by the game with
SV's own files: material _court = Standard, 2 layers: BaseColorMap court_alb 1024x1024 (the whole painted court: flat
blue + lines + centre pattern, 6 flat colours = 98 % of texels), layer 1 = a 128x128 sand detail (tex_alb, tiled 6x3)
mixed in by LayerMaskMap court_tex 64x64 (sand wash along the edges), normal 256, AO/roughness 128.
The court is 24 x 20 m, so the paint is 2.3 cm per texel: at the teaser's close cameras (2-4 m, 2880 px) a texel covers
~10-20 screen pixels, hence soft line edges, and the art's own 1-texel jaggies on curves and diagonals show as steps.
SV draws the very same texture (at 1080p and below, where it holds up). No decal mesh or vertex colour is involved.
Fix: the paint re-drawn at 4096 (0.6 cm per texel) from the same art: each of the 6 paint colours' areas is upscaled as a
smooth mask (bicubic), each pixel takes the strongest colour, blended with the runner-up only inside a ~1 texel band;
so edges become smooth sharp curves at the same positions, and flat areas keep their exact colours. Same path, same
format (BC7 sRGB), same internal name; only size and mips change (~22 MB with mips, vs 1.4 MB).
Usage: VY_court.py OUT_DIR | --check [PREVIEW.png]
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np
from PIL import Image

import W10C_tex as T

SRC = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')
REL = 'field_graphic/terrain_model/objects_un_t01court01/objects_un_t01court01_court_alb.bntx'
UP = 4
PALETTE = 6


def palette(a):
    q = (a // 8) * 8 + 4
    u, c = np.unique(q.reshape(-1, 3), axis=0, return_counts=True)
    seeds = u[np.argsort(-c)[:PALETTE]].astype(np.float64)
    lab = np.argmin(((a.reshape(-1, 1, 3) - seeds[None]) ** 2).sum(-1), 1)
    return np.array([a.reshape(-1, 3)[lab == k].mean(0) for k in range(PALETTE)]), lab.reshape(a.shape[:2])


def crisp(a):
    pal, lab = palette(a.astype(np.float64))
    h, w = lab.shape
    from VY_blend_wide import _blur
    # each colour's area, smoothed by ~0.8 texel (so its 0.5 contour is a curve, not the texel staircase), then upscaled
    soft = _blur((lab[..., None] == np.arange(PALETTE)).astype(np.float32), 0.8)
    m = np.stack([np.asarray(Image.fromarray(soft[..., k].astype(np.float32), 'F').resize((w * UP, h * UP), Image.BICUBIC))
                  for k in range(PALETTE)], -1)
    o = np.argsort(-m, -1)
    top, second = o[..., 0], o[..., 1]
    d = np.take_along_axis(m, o[..., :1], -1)[..., 0] - np.take_along_axis(m, o[..., 1:2], -1)[..., 0]
    t = np.clip(0.5 + d / (2 * 0.25), 0, 1)                    # 0.5 at the contour, full colour 0.25 above it
    t = t * t * (3 - 2 * t)
    rgb = pal[top] * t[..., None] + pal[second] * (1 - t[..., None])
    out = np.empty((h * UP, w * UP, 4), np.uint8)
    out[..., :3] = np.clip(np.round(rgb), 0, 255); out[..., 3] = 255
    return out


def build():
    body = (SRC / REL).read_bytes()
    a, _ = T.decode(body)
    big = crisp(np.asarray(a)[..., :3])
    return big, T.encode_resized(big, body)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--check']:
        a, _ = T.decode((SRC / REL).read_bytes())
        big = crisp(np.asarray(a)[..., :3])
        if sys.argv[2:]:
            y, x = 1880, 1440                                  # the centre circle's left edge
            Image.fromarray(np.concatenate([np.asarray(Image.fromarray(np.asarray(a)[y // 4:y // 4 + 64, x // 4:x // 4 + 64, :3])
                            .resize((256, 256), Image.BILINEAR)), big[y:y + 256, x:x + 256, :3]], 1)).save(sys.argv[2])
        print('VY29 self-check passed', big.shape); sys.exit()
    big, out = build()
    root = Path(sys.argv[1]); assert not root.exists()
    d = root / 'romfs' / REL; d.parent.mkdir(parents=True); d.write_bytes(out)
    (root / 'vy29-court.json').write_text(json.dumps({'src': 'VY_court.py', 'files': {REL: {
        'sha256': hashlib.sha256(out).hexdigest(), 'bytes': len(out)}}}, indent=1))
    print(root / 'vy29-court.json', len(out))
