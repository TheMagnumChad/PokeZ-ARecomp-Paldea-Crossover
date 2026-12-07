"""WJ: Pokédex title subheadings (PALDEA / KITAKAMI / BLUEBERRY / NATIONAL) in the stock LUMIOSE treatment.

Source art: the stock top-page textures grptext_pokedex_subtitle_00 (LUMIOSE, baked treatment) and _01 (HYPERSPACE, clean
white letters), decoded from the player's Z-A pokedex_top archive (private D: extract). No font file exists for these
letters (they are drawn art), so words are assembled from the stock letters at their native size (34 px cap height,
y 27..60) and tracking; letters neither word holds (D, K, T, B, N) are built from stock letter parts (stems, bars,
bowls, diagonals). The treatment is measured from LUMIOSE: white core, cyan glow (0,204,255), and a translucent
light-cyan copy offset (-1, +8); the side lines are cut from the LUMIOSE texture itself.
fit()      measure the treatment (prints parameters and the LUMIOSE re-render error)
render()   write the four 1200x90 RGBA textures + D:/Games/Paldea/temp/wj/title-preview.png (stock vs new, full size)
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageFilter

TEX = Path('D:/Games/Paldea/temp/wj/tex')
OUT = Path('D:/Games/Paldea/temp/wj')
GLOW = np.array([0, 204, 255]) / 255
WORDS = {'paldea': 'PALDEA', 'kitakami': 'KITAKAMI', 'blueberry': 'BLUEBERRY', 'national': 'NATIONAL'}
Y0, Y1 = 27, 61          # core rows of both stock textures
# glyph column spans in the stock textures (core runs, measured)
HYPER = dict(zip('HYPERSPACE', [(387, 423), (431, 468), (477, 512), (520, 553), (563, 599), (606, 642), (651, 686),
                                (689, 730), (734, 770), (779, 812)]))
LUMI = dict(zip('LUMIOSE', [(459, 489), (496, 532), (542, 586), (597, 605), (614, 655), (661, 698), (707, 740)]))
LINES = ((150, 430), (770, 1050))   # left / right decorative lines in the LUMIOSE texture (with their glow)
GAP = 8                  # stock tracking between letter cores (HYPERSPACE 7-9 px, LUMIOSE 7-10 px)


def load(name):
    return np.asarray(Image.open(TEX / f'{name}.png')).astype(float) / 255


def blur(m, s):
    if s <= 0:
        return m
    return np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(s))).astype(float) / 255


def shift(m, dx, dy):
    o = np.zeros_like(m)
    h, w = m.shape
    o[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = m[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return o


def core_of_lumiose(a):
    return np.clip((a[:, :, :3].min(2) - 0.85) / 0.15, 0, 1) * (a[:, :, 3] > 0.7)


def treat(M, p):
    """RGBA (straight alpha) from a core mask with the measured LUMIOSE treatment p."""
    G = np.clip(blur(M, p['glow_sigma']) * p['glow_alpha'], 0, 1)
    S = np.clip(blur(shift(M, p['dx'], p['dy']), p['shadow_blur']) * p['shadow_alpha'], 0, 1)
    a_gs = S + (1 - S) * G
    pre_gs = S[..., None] * p['shadow_rgb'] + ((1 - S) * G)[..., None] * GLOW
    a = M + (1 - M) * a_gs
    pre = M[..., None] * 1.0 + (1 - M)[..., None] * pre_gs
    rgb = pre / np.maximum(a, 1e-6)[..., None]
    return np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)])


def fit():
    a = load('grptext_pokedex_subtitle_00^q')
    A = a[:, 440:760]
    M = core_of_lumiose(A)
    pre_obs = A[:, :, :3] * A[:, :, 3:4]
    best = None
    for gs in (4, 5, 6, 7):
        for ga in (0.8, 1.0, 1.2, 1.4):
            for sb in (0, 1, 2):
                for sa in (0.3, 0.4, 0.5, 0.6):
                    for sr in (0.35, 0.5, 0.65):
                        p = dict(glow_sigma=gs, glow_alpha=ga, dx=-1, dy=8, shadow_blur=sb, shadow_alpha=sa,
                                 shadow_rgb=np.array([sr, 0.9, 1.0]))
                        t = treat(M, p)
                        e = ((t[:, :, :3] * t[:, :, 3:4] - pre_obs) ** 2).mean() + ((t[:, :, 3] - A[:, :, 3]) ** 2).mean()
                        if best is None or e < best[0]:
                            best = (e, p)
    return best


PARAMS = None


def params():
    global PARAMS
    if PARAMS is None:
        PARAMS = fit()[1]
    return PARAMS


def glyphs():
    """Clean core masks (34 px tall) for every letter the four words need."""
    hy, lu = load('grptext_pokedex_subtitle_01^q'), load('grptext_pokedex_subtitle_00^q')
    hmask = hy[Y0:Y1, :, 3] * np.clip((hy[Y0:Y1, :, :3].min(2) - 0.5) / 0.5, 0, 1)
    lmask = core_of_lumiose(lu)[Y0:Y1]
    g = {c: hmask[:, a:b + 1] for c, (a, b) in HYPER.items()}
    for c, (a, b) in LUMI.items():
        g.setdefault(c, lmask[:, a:b + 1])
    h = Y1 - Y0
    I, E, P, O, M, Y, R = g['I'], g['E'], g['P'], g['O'], g['M'], g['Y'], g['R']
    stem = I                                   # stock vertical stroke (I)
    sw = stem.shape[1]
    arm = E[:, int(E.shape[1] * 0.6)]          # a column through E's arms: its top run is the arm thickness
    start = int(np.argmax(arm > 0.5))
    bar_h = start + int(np.argmax(arm[start:] < 0.5))       # rows 0..bar_h hold the arm (antialiased edges included)
    assert 4 <= bar_h - start <= 12, f'E top arm thickness {bar_h - start}'
    # T: E's top arm across the full width (its own antialiased rows), centred stem; width = E + 4
    w = E.shape[1] + 4
    T = np.zeros((h, w))
    T[:bar_h + 1, :] = arm[:bar_h + 1, None]
    T[:, (w - sw) // 2:(w - sw) // 2 + sw] = np.maximum(T[:, (w - sw) // 2:(w - sw) // 2 + sw], stem)
    # D: P's stem + O's right half (bowl), same width as O
    D = np.zeros_like(O)
    half = O.shape[1] // 2
    D[:, half:] = O[:, half:]
    D[:, :sw] = np.maximum(D[:, :sw], stem)
    rows = (O[:, half] > 0.5).nonzero()[0]
    top_t, bot_t = (O[:, half] > 0.5)[:h // 2].sum(), (O[:, half] > 0.5)[h // 2:].sum()
    D[:top_t, :half] = 1.0
    D[h - bot_t:, :half] = 1.0
    D[:, :sw] = np.maximum(D[:, :sw], stem)
    # B: P's bowl on top, a slightly wider copy of it at the bottom (stacked bowls)
    pb = P.copy()
    mid = h // 2
    B = np.zeros((h, P.shape[1] + 2))
    B[:, :P.shape[1]] = P
    lower = np.asarray(Image.fromarray((P[:mid + 4] * 255).astype(np.uint8)).resize((P.shape[1] + 2, h - mid + 3))).astype(float) / 255
    B[mid - 3:, :] = np.maximum(B[mid - 3:, :], lower[:h - mid + 3])
    B[:, :sw] = np.maximum(B[:, :sw], stem)
    # N: M's left stem + its left diagonal continued, H's right stem; width of H
    H = g['H']
    N = np.zeros_like(H)
    N[:, :sw] = stem
    N[:, -sw:] = stem
    # diagonal: rasterise a parallelogram from top-left to bottom-right with the M diagonal's thickness
    thick = sw + 2
    yy, xx = np.mgrid[:h, :N.shape[1]]
    span = N.shape[1] - sw
    centre = yy / (h - 1) * (span - sw) + sw * 0.5 + sw / 2
    N = np.maximum(N, np.clip(thick / 2 + 0.5 - np.abs(xx - centre), 0, 1))
    # K: stem + Y's upper-right arm (rising) + R's leg (falling)
    K = np.zeros((h, R.shape[1]))
    K[:, :sw] = stem
    yy, xx = np.mgrid[:h, :K.shape[1]]
    up = (K.shape[1] - 1) - (yy / (h / 2)) * (K.shape[1] - sw - 2)         # upper arm: from top-right to mid-stem
    lo = sw + 2 + ((yy - h / 2) / (h / 2)) * (K.shape[1] - sw - 3)           # leg: from mid-stem to bottom-right
    K = np.maximum(K, np.where(yy <= h / 2 + 2, np.clip(thick / 2 + 0.5 - np.abs(xx - up), 0, 1), 0))
    K = np.maximum(K, np.where(yy >= h / 2 - 2, np.clip(thick / 2 + 0.5 - np.abs(xx - lo), 0, 1), 0))
    g.update(T=np.clip(T, 0, 1), D=np.clip(D, 0, 1), B=np.clip(B, 0, 1), N=np.clip(N, 0, 1), K=np.clip(K, 0, 1))
    return g


def word_mask(word, g):
    parts = [g[c] for c in word]
    w = sum(p.shape[1] for p in parts) + GAP * (len(parts) - 1)
    m = np.zeros((Y1 - Y0, w))
    x = 0
    for p in parts:
        m[:, x:x + p.shape[1]] = np.maximum(m[:, x:x + p.shape[1]], p)
        x += p.shape[1] + GAP
    return m


def texture(word, g, p, lumi):
    """1200x90 RGBA: treated word centred like LUMIOSE (centre x = 600), stock side lines moved to the word."""
    m = word_mask(word, g)
    canvas = np.zeros((90, 1200))
    x0 = 600 - m.shape[1] // 2
    canvas[Y0:Y1, x0:x0 + m.shape[1]] = m
    out = treat(canvas, p)
    # side lines: stock LUMIOSE gap between line end and letters is 459 - 410 = 49 px; keep it
    left, right = lumi[:, LINES[0][0]:LINES[0][1]], lumi[:, LINES[1][0]:LINES[1][1]]
    lx = x0 - 49 - (410 - LINES[0][0])
    rx = x0 + m.shape[1] + 49 - (788 - LINES[1][0])
    for seg, at in ((left, lx), (right, rx)):
        a0, a1 = max(at, 0), min(at + seg.shape[1], 1200)
        if a1 <= a0:
            continue
        s = seg[:, a0 - at:a1 - at]
        dst = out[:, a0:a1]
        a = s[:, :, 3:4] + dst[:, :, 3:4] * (1 - s[:, :, 3:4])
        rgb = (s[:, :, :3] * s[:, :, 3:4] + dst[:, :, :3] * dst[:, :, 3:4] * (1 - s[:, :, 3:4])) / np.maximum(a, 1e-6)
        out[:, a0:a1] = np.dstack([rgb, a])
    return out


def render():
    p = params()
    g = glyphs()
    lumi = load('grptext_pokedex_subtitle_00^q')
    re_l = texture('LUMIOSE', g, p, lumi)
    err = float(np.abs(re_l[:, :, 3] - lumi[:, :, 3]).mean())
    images = {'lumiose (stock)': lumi, 'lumiose (re-rendered, check)': re_l}
    for key, word in WORDS.items():
        t = texture(word, g, p, lumi)
        Image.fromarray((t * 255 + 0.5).astype(np.uint8)).save(OUT / f'subtitle_{key}.png')
        images[key] = t
    bg = np.array([30, 60, 90]) / 255     # the title page's dark blue, for the preview only
    rows = []
    for t in images.values():
        rows.append(t[:, :, :3] * t[:, :, 3:4] + bg * (1 - t[:, :, 3:4]))
        rows.append(np.tile(bg, (6, 1200, 1)))
    Image.fromarray((np.vstack(rows) * 255 + 0.5).astype(np.uint8)).save(OUT / 'title-preview.png')
    return {'params': {k: (v.tolist() if hasattr(v, 'tolist') else v) for k, v in p.items()}, 'lumiose_alpha_err': err,
            'labels': list(images)}


if __name__ == '__main__':
    print(render())
