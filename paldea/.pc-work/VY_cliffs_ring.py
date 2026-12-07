"""VY round 14: SV cliffs on the inland neighbours too. The streaked mid-distance face is bare heightfield in a tile
whose p1_vwr detail scene never streams in (starved after the load phase), so its SV cliff meshes never appear.
Court-adjacent inland tiles 04_02 / 05_02 hold 22 / 24 such models (sea tiles 04_00/05_00 hold none).
ring = vy12 'all' (res + 0401/0501 cliffs) + the plain cliff/rock objects of p1_vwr0402/0502 appended (new ids) to
their always-loaded block scenes p1_bk0402/0502, the pattern vhn-28a proved safe.
Usage: VY_cliffs_ring.py OUT_DIR | --check
"""
import hashlib
import json
import sys
from pathlib import Path

import W4_scene_write as W
import VY_cliffs_bk as C
import VY_stream_variants as V

RING = ('0402', '0502')


def files():
    out = dict(C.files()['all'])
    for b in RING:
        add = C.plain(b)
        assert add, b
        bk = V._read(V.BK.format(b=b, s='{s}'))
        bk['objects'] += add
        data = W.write(bk)
        assert W.parse(data) == bk
        out.update({V.BK.format(b=b, s=x): data for x in ('', '_0')})
    return out


if __name__ == '__main__':
    f = files()
    if sys.argv[1:] in ([], ['--check']):
        print('VY14 ring self-check passed:', len(f), 'files'); sys.exit()
    out = Path(sys.argv[1]); rep = {}
    for rel, body in f.items():
        d = out / 'ring' / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
        rep[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    (out / 'vy14-cliffs-ring.json').write_text(json.dumps({'VH_EXTRA': [C.P + 'vy-overlay/romfs', str(out / 'ring' / 'romfs'),
        C.P + 'vy7-overlay/layers/romfs'], 'files': rep, 'note': 'superset of vy12 cliffs-all; add vy14 ground after'}, indent=1))
    print(len(rep))
