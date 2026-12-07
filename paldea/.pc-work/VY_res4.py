"""VY: vy5 'res' (ground scene p1_gXXYY always-loaded, removed from its streamed tile group) extended to the inland
tiles 04_02 / 05_02. Evidence: from the court their groups start (340 terrain colliders, grass, water, cave colliders
read in 26a3/54a/34a) but their ground meshes (m2a*, m34*) and SV cliffs never load: the loader stops ~12-25 s after
the load, the same starvation res fixed for 0401/0501. So the view inland stays on their LOD tile (top-down bake,
shared texture name) = the stretched green. Ground scenes are the class proven safe resident (22a/24c/28a);
cliffs (p1_vwr) stay streamed. Reuses VY_stream_variants.res_l / res_bk unchanged.
Usage: VY_res4.py OUT_DIR | --check
"""
import hashlib, json, sys
from pathlib import Path

import W4_scene_write as W
import VY_stream_variants as V

TILES = ('0401', '0501', '0402', '0502')


def files():
    out = {}
    for b in TILES:
        out.update({V.L.format(b=b, s=x): W.write(V.res_l(V._read(V.L.format(b=b, s='{s}')), b)) for x in ('', '_0')})
        out.update({V.BK.format(b=b, s=x): W.write(V.res_bk(V._read(V.BK.format(b=b, s='{s}')), b)) for x in ('', '_0')})
    res = V.files()['res']
    assert all(out[k] == v for k, v in res.items()), 'must equal vy5 res on 0401/0501'
    return out


if __name__ == '__main__':
    f = files()
    if sys.argv[1:] in ([], ['--check']):
        print('VY18 res4 self-check passed:', len(f), 'files (= vy5 res + 0402/0502)'); sys.exit()
    root = Path(sys.argv[1]); assert not root.exists(); rows = {}
    for rel, body in f.items():
        d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
        rows[rel] = {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
    (root / 'vy18-res4.json').write_text(json.dumps({'source': V.SRC, 'files': rows}, indent=1))
    print(len(rows))
