"""WJ: Paldea map art composed the way SV's own tile set is laid out (new; the old paldea_small.png composer is untouched).

Source: the player's Violet ymap_ter_small tiles as dumped from their copy into D:/Games/Paldea/temp/wa/pins
(ymap_ter_small_II_JJ.png two-digit, ymap_ter_small_III_JJJ.png three-digit) and ymap_panorama_00^q
(temp/wa/pins/svmap2/ymap_panorama_00_q.png). Everything stays private on D:.

SV's tile roles (read off the tile set itself, see WJ_map_compose.md):
  core      II_JJ, I,J = 0..9: the 10x10 terrain (300 px each), column I east, row J north.
  ring      III_JJJ on the square ring I or J in {1, 12} (44 tiles): a vignette that fades the core's sea edge to the
            navy background. Its index space is the core's plus 2 (ring 1 is west of core column 0, ring 12 east of
            core column 9). The old art pasted these at the core's own indices (offset 0), covering 8 core tiles.
  000_000   1x1 navy (26,48,80): the fill beyond the ring (SV's background); never needed inside the canvas below.
Canvas = exactly the ring (indices 1..12): 12 x 300 = 3600 px, so no fill or empty canvas shows.
  ring (I,J) at x = 300*(I-1), y = 300*(12-J);  core (i,j) at x = 300*(i+1), y = 300*(10-j)
Pin transform (XG uv: u = X/5000, v = 1 + Z/5000): x = 300 + 3000u, y = 300 + 3000v  (old 3900 art: x = 3000u, y = 900 + 3000v).
Outputs (D:/Games/Paldea/temp/wa/pins/, beside the old art):
  paldea_small_v2.png   3600 px close/normal art
  paldea_far_v1.png     SV's separate far-zoom art ymap_panorama_00^q (towers + Academy painted in), unchanged pixels
Usage: WJ_map_compose.py [build | check]
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image

SRC = Path('D:/Games/Paldea/temp/wa/pins')
PANO = SRC / 'svmap2/ymap_panorama_00_q.png'
OUT = SRC / 'paldea_small_v2.png'
FAR = SRC / 'paldea_far_v1.png'
T = 300
RING = [(i, j) for i in range(1, 13) for j in range(1, 13) if i in (1, 12) or j in (1, 12)]


def tile(name):
    im = Image.open(SRC / f'ymap_ter_small_{name}.png').convert('RGBA')
    assert im.size == (T, T) and im.getextrema()[3][0] >= 254, name    # 254 = BC7 alpha noise: opaque
    return im.convert('RGB')


def compose():
    art = Image.new('RGB', (12 * T, 12 * T), (255, 0, 255))      # magenta: any uncovered pixel would show
    for i, j in RING:
        art.paste(tile(f'{i:03}_{j:03}'), (T * (i - 1), T * (12 - j)))
    for i in range(10):
        for j in range(10):
            art.paste(tile(f'{i:02}_{j:02}'), (T * (i + 1), T * (10 - j)))
    return art


def far():
    return Image.open(PANO).convert('RGBA')      # SV draws it with alpha over its own background: keep alpha


def digest(im):
    return sha256(im.tobytes()).hexdigest()


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'check'
    art, pano = compose(), far()
    if cmd == 'build':
        art.save(OUT)
        pano.save(FAR)
    ok = digest(Image.open(OUT).convert('RGB')) == digest(art) and digest(Image.open(FAR).convert('RGBA')) == digest(pano)
    print(json.dumps({'ok': ok, 'art': str(OUT), 'size': art.size, 'far': str(FAR), 'far_size': pano.size,
                      'art_sha256': digest(art), 'far_sha256': digest(pano)}))
