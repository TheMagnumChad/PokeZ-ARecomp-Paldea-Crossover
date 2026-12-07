"""XT round 4: one PNG strip of the Paldea cycle as designed (xt-daynight-03|sv + xt-glow-01), offline approximation.
Rows: sky zenith, sky horizon (BC5 samples of Violet's sky), sun/moon colour x intensity, ambient (sv), horizon fog,
house02 stained glass + lighthouse beam (Violet 24h clips), relit court (XT_composite model). Output
D:/Games/Paldea/temp/xt/xt-cycle-strip.png and the numbers printed for XT_cycle_summary.md.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import BC3_assets as B  # noqa: E402
import BC5_sky as S  # noqa: E402
import XT_composite as XC  # noqa: E402
import XT_daynight2 as X2  # noqa: E402

HOURS = (6, 9, 12, 15, 18, 19.5, 21, 0, 3)
T = XC.T


def clip(points, h):
    f = h * 10                                         # 241 frames = 24 h
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t0 <= f <= t1:
            return v0 + (v1 - v0) * (f - t0) / (t1 - t0) if t1 > t0 else v1
    return points[-1][1]


GLASS = [(0, 4.0), (79, 4.0), (80, 0), (180, 0), (182, .8), (184, 1.6), (186, 2.4), (188, 3.2), (190, 4.0), (240, 4.0)]
BEAM = [(0, 1.0), (60, 1.0), (61, 0), (180, 0), (181, 1.0), (240, 1.0)]


def main():
    violet, stock = X2.masters()
    sky = S.Sky(violet, stock)
    v = B.summary(violet)
    z = B.summary(stock)
    fog = X2.sampled(violet, 'Fog', 'HorizonFogColor', 4)
    img = np.asarray(Image.open(XC.FRAME).convert('RGB').resize((240, 135)), dtype=np.float32) / 255
    lin = img[60:135] ** 2.2
    src = XC.light(z, XC.SRC_HOUR)
    norm = XC.lum if False else None
    l12 = XC.light(v, 12.0)
    k = float(XC.light(z, 12.0) @ [.2126, .7152, .0722]) / float(l12 @ [.2126, .7152, .0722])
    cw, sh = 150, 34
    rows = ['sky zenith', 'sky horizon', 'sun / moon', 'ambient', 'horizon fog', 'glass + beam']
    H = 22 + sh * len(rows) + lin.shape[0] + 8
    canvas = Image.new('RGB', (110 + cw * len(HOURS), H), (16, 16, 16))
    d = ImageDraw.Draw(canvas)
    for j, r in enumerate(rows + ['court (relit)']):
        d.text((4, 22 + j * sh + 10), r, fill=(225, 225, 225))

    def sw(rgb, scale=1.0):
        rgb = np.clip(np.array(rgb[:3]) * scale, 0, None)
        m = max(rgb.max(), 1.0)
        return tuple(int(255 * (c / m) ** (1 / 2.2)) for c in rgb)

    for i, h in enumerate(HOURS):
        x = 110 + i * cw
        d.text((x + 50, 5), f'{int(h):02d}:{int(h % 1 * 60):02d}', fill=(230, 230, 230))
        s = sky.values(h)
        sun = XC.curve(v, 'dir_0.Intensity', h)[0]
        sunc = XC.curve(v, 'dir_0.Color', h)
        amb = XC.curve(v, 'ProbeMain.DiffuseProbeIntensity', h)[0]
        g, b = clip(GLASS, h), clip(BEAM, h)
        cells = [sw(s['SkyZenithColor']), sw(s['SkyHorizonColor']), sw(sunc, sun / 6.5),
                 sw((1, 1, 1), amb * 2), sw([t(h) for t in fog]), None]
        for j, c in enumerate(cells):
            box = [x, 22 + j * sh, x + cw - 4, 22 + j * sh + sh - 4]
            if c is None:
                d.rectangle([x, box[1], x + cw // 2 - 4, box[3]], fill=sw((1.0, .75, .35), g / 4))
                d.rectangle([x + cw // 2, box[1], box[2], box[3]], fill=sw((1.0, .95, .8), b))
            else:
                d.rectangle(box, fill=c)
        out = np.clip(lin * (XC.light(v, h) * k / src), 0, 1) ** (1 / 2.2)
        canvas.paste(Image.fromarray((out * 255).astype(np.uint8)).resize((cw - 4, lin.shape[0])),
                     (x, 22 + sh * len(rows)))
        print(f'{h:5.1f} zenith {tuple(round(c, 2) for c in s["SkyZenithColor"][:3])} sun {sun:.1f} '
              f'{tuple(round(c, 2) for c in sunc)} amb {amb:.2f} stars {s["SkyStarsIntensity"][0]:.2f} '
              f'glass {g:.1f} beam {b:.0f}')
    canvas.save(T / 'xt-cycle-strip.png')


if __name__ == '__main__':
    main()
