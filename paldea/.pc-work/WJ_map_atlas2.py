"""WJ: host-format Paldea map atlases from SV-correct art (new; TC_map_atlas.py / the role hashes are untouched).

Same encoder and layout as TC (violet_paldea_private_map_atlas.encode_mip -> za_private_map_atlas_backend.linear_blocks):
4096 x 4096 BC1, linear block order, 8,388,608 bytes, no header; fast hash = tex_hash_full (what the host compares).
Art = D:/Games/Paldea/temp/wa/pins/paldea_small_v3.png (WJ_map_compose2.py, SV's own tile rule from main.blua /29957).

The host draws the role-2 atlas over the stock Z-A map quad and pins at x = w * X/5000, y = h * (1 + Z/5000).
On v3 that world square is exactly the crop (300, 600)-(3300, 3600) (34 Pokemon Centers fitted, 32 within 15 px):
  world   private/wj-map-atlas-02/host/map/paldea.bc1    crop = world square; drop-in for role 2 (same pin math).
          Fixes the old atlas's wrapped row (TC's assemble puts SV row _00, the north edge, at the bottom).
  ring    private/wj-map-atlas-02r/host/map/paldea.bc1   whole v3 (ring on all sides); needs the host pin math
          x = w * (300 + 3000u)/3600, y = h * (600 + 3000v)/3600 (u = X/5000, v = 1 + Z/5000).
  far     private/wj-map-far-01/host/map/paldea_far.bc1  SV's ymap_panorama_00^q over its overall background
          colour; SV shows it on a separate screen (ymap_overall), see temp/wj/map/vx-far-zoom.md.
Usage: WJ_map_atlas2.py [build | check]
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import violet_paldea_private_map_atlas as atlas      # noqa: E402
import za_private_map_atlas_backend as backend       # noqa: E402

PINS = Path('D:/Games/Paldea/temp/wa/pins')
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
ART = PINS / 'paldea_small_v3.png'
ART_SHA = '40da886c91bdb728afcf58d88c74478abcec076dcdd41ea8560eed96e0936bfb'
PANO = PINS / 'svmap2/ymap_panorama_00_q.png'
BG = PINS / 'svmap3/ymap_main_overall_bg_00_o.png'
SIDE, BYTES = 4096, 4096 * 4096 // 2
OUT = {'world': PRIVATE / 'wj-map-atlas-02/host/map/paldea.bc1',
       'ring': PRIVATE / 'wj-map-atlas-02r/host/map/paldea.bc1',
       'far': PRIVATE / 'wj-map-far-01/host/map/paldea_far.bc1'}


def images():
    art = Image.open(ART).convert('RGB')
    assert sha256(art.tobytes()).hexdigest() == ART_SHA, 'v3 art changed'
    bg = tuple(int(c) for c in np.asarray(Image.open(BG).convert('RGB')).reshape(-1, 3).mean(0).round())
    far = Image.new('RGB', (900, 900), bg)
    pano = Image.open(PANO).convert('RGBA')
    far.paste(pano, (0, 0), pano.getchannel('A'))
    return {'world': art.crop((300, 600, 3300, 3600)), 'ring': art, 'far': far}, bg


def encode(image):
    blob = backend.linear_blocks(atlas.encode_mip(image), atlas.mip.SIDE, atlas.mip.BLOCK_HEIGHT)
    assert len(blob) == BYTES
    return blob


def info(blob):
    return {'bytes': len(blob), 'sha256': sha256(blob).hexdigest(),
            'fast_hash': f'{backend.mip.mips.tex_hash_full(memoryview(blob)):016x}'}


def build():
    ims, bg = images()
    rows = {}
    for key, path in OUT.items():
        assert not path.exists(), f'{path} exists: new versioned files only'
        path.parent.mkdir(parents=True, exist_ok=True)
        blob = encode(ims[key])
        path.write_bytes(blob)
        rows[key] = {'path': str(path), 'source_size': list(ims[key].size)} | info(blob)
    rows['about'] = {'art': str(ART), 'art_sha256': ART_SHA, 'far_background_rgb': bg,
                     'host_role2_hash_today': 'e82b59d3f5b7f1fe', 'tool': 'WJ_map_atlas2.py'}
    for key in OUT:
        (OUT[key].parents[1] / 'manifest.json').write_text(json.dumps(rows[key] | {'about': rows['about']}, indent=1))
    return rows


def check():
    res = {}
    for key, path in OUT.items():
        m = json.loads((path.parents[1] / 'manifest.json').read_text())
        res[key] = info(path.read_bytes()) == {k: m[k] for k in ('bytes', 'sha256', 'fast_hash')}
    return res


if __name__ == '__main__':
    print(json.dumps(build() if (sys.argv[1:2] or ['check'])[0] == 'build' else check(), indent=1))
