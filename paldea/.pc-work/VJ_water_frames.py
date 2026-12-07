"""VJ phase 2: frame sequence of the water-tank ripple motion (UVScaleOffsetNormal offset as the .tracm curve
drives it over one defaultwait01 loop: 161 frames, 1 tile in U and V). Writes water_frame_<k>.png and
water_frames_strip.png to D:/Games/Paldea/temp/vj/."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
import VJ_preview as VP
import VJ_render as R

OUT = VP.OUT
FRAMES = (0, 27, 54, 81, 108, 135)       # of 160


def main():
    tiles = []
    for f in FRAMES:
        ms = VP.mesh881_water(offset=(f / 160.0, f / 160.0))
        P = np.concatenate([m['P'] for m in ms])
        lo, hi = P.min(0), P.max(0)
        cam = R.camera_for(P, 100, 25, zoom=2.4, target=lo + (hi - lo) * np.array([0.62, 0.62, 0.42]),
                           radius=np.linalg.norm(hi - lo) / 2)
        img = R.render(ms, cam, size=(560, 560))
        Image.fromarray(img).save(OUT / ('water_frame_%03d.png' % f))
        tiles.append(img)
        print('frame', f, flush=True)
    strip = np.concatenate(tiles, 1)
    Image.fromarray(strip).save(OUT / 'water_frames_strip.png')


if __name__ == '__main__':
    main()
