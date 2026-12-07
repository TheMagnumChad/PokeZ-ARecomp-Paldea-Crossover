"""XT round 3: offline relight of a real court frame under each ambient candidate (approximation, not a render).

Source: vhn-82t frame_08900 (Cabo Poco court on arrival, clock ~04:39, no light layer -> Z-A master).
Model (inferred): unbaked ground radiance ~ albedo x (sun_I x sun_rgb x 0.6 + probe_I x probe_rgb); 0.6 = assumed
sun cosine. Each pixel (linearised, gamma 2.2) is scaled per channel by L_variant(h) / L_za(04:39). To compare hue
rather than the masters' different absolute scales (Violet sun 6.5 vs Z-A 3.8, different tonemaps), each variant is
normalised so its 12:00 luminance equals Z-A's 12:00 luminance; its own day/night ratio is kept.
Rows: za (stock master), sv (Violet as shipped: neutral probe 0.5), gihue (probe = Violet GI hue, level 0.5 at noon),
sv-night (sv + XT3 night floor). Columns 12:00, 18:30, 00:00.
Output: D:/Games/Paldea/temp/xt/xt3-composite.png
"""
import sys
from bisect import bisect_right
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import BC3_assets as B  # noqa: E402
import XT_daynight3 as X3  # noqa: E402

FRAME = 'D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/vhn-82t/data/build/frames/frame_08900.png'
T = Path('D:/Games/Paldea/temp/xt')
HOURS = (12.0, 18.5, 0.0)
SRC_HOUR = 4.65


def curve(summary, name, h):
    v = summary[name]
    out = []
    for i in range(min(3, len(v['base']))):
        k = sorted(v['keys'][i]) if v['keys'] and v['keys'][i] else None
        if not k:
            out.append(v['base'][i])
            continue
        ts = [t for t, _ in k]
        j = bisect_right(ts, h)
        if j == 0 or j >= len(k):
            out.append(k[0 if j == 0 else -1][1])
            continue
        (t0, v0), (t1, v1) = k[j - 1], k[j]
        out.append(v0 + (v1 - v0) * (h - t0) / (t1 - t0) if t1 > t0 else v1)
    return np.array(out * (3 // len(out)) if len(out) == 1 else out)


def light(s, h, probe_rgb=None, probe_i=None):
    sun = curve(s, 'dir_0.Intensity', h)[0] * curve(s, 'dir_0.Color', h) * 0.6
    amb = (probe_i if probe_i is not None else curve(s, 'ProbeMain.DiffuseProbeIntensity', h)[0]) * \
        (probe_rgb if probe_rgb is not None else curve(s, 'ProbeMain.DiffuseProbeColor', h))
    return sun + amb


def main():
    v = B.summary(Path(T / 'violet-master.trlgt').read_bytes())
    z = B.summary(Path(T / 'za-master.trlgt').read_bytes())
    night = {h: (np.array(c), i) for h, c, i in X3.FLOOR}

    def floor(h):
        hs = sorted(night)
        j = bisect_right(hs, h)
        a, b = hs[max(j - 1, 0)], hs[min(j, len(hs) - 1)]
        u = 0 if b == a else (h - a) / (b - a)
        return night[a][0] * (1 - u) + night[b][0] * u, night[a][1] * (1 - u) + night[b][1] * u

    def gi(h):
        c = curve(v, 'GILightCommon.Color', h)
        return c / c.max()

    variants = {
        'za (stock master)': lambda h: light(z, h),
        'sv (Violet as shipped)': lambda h: light(v, h),
        'gihue (Violet GI hue)': lambda h: light(v, h, gi(h), None),
        'sv-night (XT3 floor)': lambda h: light(v, h, *floor(h)),
    }
    img = np.asarray(Image.open(FRAME).convert('RGB').resize((480, 270)), dtype=np.float32) / 255
    crop = img[120:270]                                     # court + sand, lower part of the frame
    lin = crop ** 2.2
    src = light(z, SRC_HOUR)
    lum = lambda rgb: float(rgb @ np.array([0.2126, 0.7152, 0.0722]))   # noqa: E731
    w, hgt = crop.shape[1], crop.shape[0]
    canvas = Image.new('RGB', (180 + w * len(HOURS), 24 + hgt * len(variants)), (18, 18, 18))
    d = ImageDraw.Draw(canvas)
    for ci, h in enumerate(HOURS):
        d.text((180 + ci * w + w // 2 - 20, 6), f'{int(h):02d}:{int(h % 1 * 60):02d}', fill=(230, 230, 230))
    report = []
    for ri, (name, fn) in enumerate(variants.items()):
        norm = lum(light(z, 12.0)) / lum(fn(12.0))
        d.text((6, 24 + ri * hgt + hgt // 2), name, fill=(230, 230, 230))
        for ci, h in enumerate(HOURS):
            ratio = fn(h) * norm / src
            out = np.clip(lin * ratio, 0, 1) ** (1 / 2.2)
            canvas.paste(Image.fromarray((out * 255).astype(np.uint8)), (180 + ci * w, 24 + ri * hgt))
            sand = out[100:150, 300:480].reshape(-1, 3).mean(0)
            report.append(f'{name:24s} {h:5.1f}h sand rgb {np.round(sand * 255).astype(int).tolist()}')
    canvas.save(T / 'xt3-composite.png')
    print('\n'.join(report))


if __name__ == '__main__':
    main()
