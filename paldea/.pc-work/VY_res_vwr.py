"""VY: vy90-res-col-vwr = vy11-res-col ('col': ground p1_g + collider-only p1_cwr resident in the tile block bk0401/0501)
+ the tile's cliff/visual scene p1_vwr0401/0501 resident the same way, so a light-class arrival cannot miss the cliff
models (XA re-answers-4: light runs read 0 cliff models; heavy runs load the tile group twice). The grass cells
(p1_qwr*, their own ConditionalStreamingGroups at 40 m) and water (p1_wwr) stay conditional. p1_vwr0401 = 31 plain
SceneObjects (cliffs, templates), no streaming groups of its own.
Risk to watch: SV cliff models during the AREA LOAD were the earlier hang class (VY round 11); vy90 makes them load then.
Built from the same store/vy-overlay sources as vy11 (VY_res_col / VY_stream_variants), same files (bk + l scenes).
Usage: VY_res_vwr.py OUT_DIR | --check
"""
import hashlib, json, sys
from pathlib import Path

import W4_scene_write as W
import VY_res_col as R
import VY_stream_variants as V

VDEP = '../../../../unity_output/p1_vwr{b}_/p1_vwr{b}.trscn'


def vwr_l(s, b):
    s = R.col_l(s, b)
    g = s['objects'][0]; key = bytes(f'p1_vwr{b}', 'ascii')
    assert sum(key in c['payload'] for c in g['children']) == 1
    g['children'] = [c for c in g['children'] if key not in c['payload']]
    s['deps'] = [d for d in s['deps'] if d != VDEP.format(b=b)]
    return s


def vwr_bk(s, b):
    s = R.col_bk(s, b)
    s['objects'].insert(2, W.subscene(VDEP.format(b=b)))
    s['deps'].insert(2, VDEP.format(b=b))
    return s


def files():
    out = {}
    for b in V.RES:
        l = W.write(vwr_l(V._read(V.L.format(b=b, s='{s}')), b))
        bk = vwr_bk(V._read(V.BK.format(b=b, s='{s}')), b); data = W.write(bk); assert W.parse(data) == bk
        out.update({V.L.format(b=b, s=x): l for x in ('', '_0')})
        out.update({V.BK.format(b=b, s=x): data for x in ('', '_0')})
    return out


if __name__ == '__main__':
    f = files()
    for b in V.RES:
        bk = W.parse(f[V.BK.format(b=b, s='_0')]); l = W.parse(f[V.L.format(b=b, s='_0')])
        assert any(f'p1_vwr{b}' in d for d in bk['deps']) and any(f'p1_cwr{b}' in d for d in bk['deps'])
        assert not any(f'p1_vwr{b}' in d or f'p1_cwr{b}' in d or f'p1_g{b}' in d for d in l['deps'])
        assert any('p1_qwr' in d for d in l['deps'])
    if sys.argv[1:] in ([], ['--check']):
        print('vy90 self-check passed:', len(f), 'files'); sys.exit()
    out = Path(sys.argv[1]); assert not out.exists(), out
    rep = {}
    for rel, body in f.items():
        d = out / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
        rep[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    (out / f'{out.name}.json').write_text(json.dumps({'src': 'VY_res_vwr.py (vy11 col + p1_vwr resident)', 'files': rep}, indent=1))
    print(len(rep), 'files ->', out)
