"""VY round 12: SV cliff/rock models on the court tiles without the hang.
vhn-28a: one cliff appended to the existing always-loaded p1_bk0401 arrived fine; a NEW resident scene
(p1_vcl*, res-cl 26c) and resident p1_vwr (res-v 24a/b) hung. So append all plain cliff/rock objects of
p1_vwr0401 (17) / p1_vwr0501 (7) to p1_bk0401 / p1_bk0501 with new ids, on top of vy5 'res'.
p1_vwr stays streamed and unchanged (its copies may z-fight once it streams in; next step drops them there).
Variants: all (24) and half (first 9 of 0401 + first 3 of 0501 = 12).
Usage: VY_cliffs_bk.py OUT_DIR | --check
"""
import hashlib
import json
import sys
from pathlib import Path

import W4_scene_write as W
import VY_stream_variants as V

P = 'D:/Games/Paldea/pc-agent-20261114/private/'


def plain(b):
    def inst(o):
        return o['type'] == 'trinity_ModelInstancerComponent' or any(inst(c) for c in o['children'])
    objs = W.parse((Path(V.SRC) / V.VWR.format(b=b, s='_0')).read_bytes())['objects']
    return [dict(o, id=W.object_id('vy12', b, k)) for k, o in enumerate(objs) if not inst(o)]


def files():
    res = V.files()['res']
    cl = {b: plain(b) for b in V.RES}
    assert {b: len(v) for b, v in cl.items()} == {'0401': 17, '0501': 7}
    out = {}
    for name, take in (('all', {'0401': 17, '0501': 7}), ('half', {'0401': 9, '0501': 3})):
        out[name] = dict(res)
        for b in V.RES:
            rel = V.BK.format(b=b, s='_0')
            bk = W.parse(res[rel])
            bk['objects'] += cl[b][:take[b]]
            data = W.write(bk)
            assert W.parse(data) == bk
            out[name].update({V.BK.format(b=b, s=x): data for x in ('', '_0')})
    return out


if __name__ == '__main__':
    f = files()
    if sys.argv[1:] in ([], ['--check']):
        print('VY12 self-check passed:', {k: len(v) for k, v in f.items()})
        sys.exit()
    out = Path(sys.argv[1])
    for name, fs in f.items():
        rep = {}
        for rel, body in fs.items():
            d = out / name / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
            rep[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
        (out / f'vy12-cliffs-{name}.json').write_text(json.dumps({'VH_EXTRA': [
            P + 'vy-overlay/romfs', str(out / name / 'romfs'), P + 'vy7-overlay/layers/romfs'], 'files': rep}, indent=1))
    print({k: len(v) for k, v in f.items()})
