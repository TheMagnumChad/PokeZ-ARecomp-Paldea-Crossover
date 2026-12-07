"""XU: the throws XU_throw_map refused (hand peak not at the release after re-timing): SV hand heights over the proven
source clip. Black = right hand height, grey = left hand, red = detected hand-speed peak, green = proposed release
pose (peak-2), blue = toss trough if any. -> D:/Games/Paldea/temp/xu/refused-throws.png + numbers."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W24_secondary as S, W24_tranm as T  # noqa: E401,E402
import XU_throw_poststep as P  # noqa: E402

PACKS = ('tr0000_primitive-tr0000_00', 'tr0020_future-tr0020_00', 'tr1020_camera-tr1020_00', 'tr1310_scaryf-tr1310_00')


def curves(rig, raw):
    a = S._anim(raw); n = int(a.frames); lt, lq = T.evaluate(rig, a, n); wt, _ = rig.world(lt, lq)
    w = wt[:, rig.index['waist']]
    r, l = wt[:, rig.index['right_hand']] - w, wt[:, rig.index['left_hand']] - w
    return r, l, np.linalg.norm(np.diff(r, axis=0), axis=1), np.linalg.norm(np.diff(l, axis=0), axis=1)


if __name__ == '__main__':
    sheet = Image.new('RGB', (1000, 4 * 220), 'white')
    for k, key in enumerate(PACKS):
        pack = P.CHARS / key
        man = json.loads((pack / 'pack-manifest.json').read_text())
        th = man['v3']['throw']
        src = P.sv_source(man, pack, th)
        rig = S.rig_of(next((pack / 'romfs').glob('ik_chara/model_uq/*/*.trskl')).read_bytes())
        r, l, vr, vl = curves(rig, src[2])
        peak = int(np.argmax(vr)); lpeak = int(np.argmax(vl))
        trough = P.toss_start(rig, src[2], peak)
        im = Image.new('RGB', (1000, 220), 'white'); d = ImageDraw.Draw(im)
        ys = np.concatenate([r[:, 1], l[:, 1]]); lo, hi = ys.min() - .05, ys.max() + .05
        px = lambda f: 10 + 980 * f / (len(r) - 1); py = lambda v: 200 - 170 * (v - lo) / (hi - lo)  # noqa: E731
        d.line([(px(i), py(v)) for i, v in enumerate(l[:, 1])], fill=(160, 160, 160), width=2)
        d.line([(px(i), py(v)) for i, v in enumerate(r[:, 1])], fill='black', width=2)
        for f, c in ((peak, 'red'), (peak - 2, 'green'), (trough, 'blue')):
            if f is not None:
                d.line([(px(f), 20), (px(f), 205)], fill=c)
        d.text((8, 2), f"{key}  clip {src[1].split('/')[-1]}  frames {len(r)}  R peak {peak} (speed {vr.max():.3f})  "
                       f"L peak {lpeak} (speed {vl.max():.3f})  W24 release {th['sv_release']}", fill='black')
        sheet.paste(im, (0, 220 * k))
        print(key, src[1].split('/')[-1], 'frames', len(r), 'R peak', peak, round(float(vr.max()), 3), 'L peak', lpeak,
              round(float(vl.max()), 3), 'R height at peak', round(float(r[peak, 1]), 2), 'trough', trough)
    out = Path('D:/Games/Paldea/temp/xu/refused-throws.png'); sheet.save(out); print(out)
