"""XR: per clip of one ported W12 species, the worst head tilt from upright (degrees) over the clip, sampled
from every rotation key, using the SV skeleton. Read-only. Run with W12_env.PYTHON.
Usage: XR_clip_tilt.py pm1016_00_00 [name-filter]   -> D:/Games/Paldea/temp/XR-tilt-<folder>.json"""
import json, math, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
zm, pm = W12_env.toolkit()
from za_trinity import unpack_quats  # noqa: E402
from XR_pose0 import mat_e, mat_q  # noqa: E402

STORE = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data')

def keys(t):
    ch = t.get('RotationChannel') or {}
    if 'Value' in ch:
        vs = [ch['Value']]
    else:
        vs = ch.get('Values') or []
    if not vs:
        return None
    return [mat_q(q) for q in unpack_quats(np.array([[v['X'], v['Y'], v['Z']] for v in vs], dtype=np.uint16))]

def run(folder, filt=''):
    d = STORE / folder[:6] / folder
    skl = json.loads(zm.to_json(str(d / (folder + '.trskl')), pm.TRSKL))['TransformNodes']
    idx = {n['Name']: i for i, n in enumerate(skl)}
    chain, c = [], 'head'
    while c:
        chain.append(c); i = skl[idx[c]].get('ParentNodeIndex', -1)
        c = skl[i]['Name'] if 0 <= i < len(skl) and skl[i]['Name'] != c else None
    chain = chain[::-1]
    rest = np.eye(3)
    for b in chain:
        rest = rest @ mat_e(skl[idx[b]]['Transform_']['Rotate'])
    up = rest[:, 0]                       # head X axis points up at rest (checked on Quaxly/Pancham/Sprigatito)
    out = {}
    for f in sorted(d.glob(folder + '_*.tranm')):
        if filt and filt not in f.name:
            continue
        tr = {t['BoneName']: t for t in json.loads(zm.to_json(str(f), pm.TRANM))['SkeletalAnimation_']['Tracks']}
        per = [keys(tr[b]) if b in tr else None for b in chain]
        n = max((len(k) for k in per if k), default=1)
        worst = 0.0
        for s in range(n):
            w = np.eye(3)
            for b, k in zip(chain, per):
                w = w @ (k[min(len(k) - 1, int(s * len(k) / n))] if k else mat_e(skl[idx[b]]['Transform_']['Rotate']))
            a = math.degrees(math.acos(max(-1, min(1, float(w[:, 0] @ up)))))
            worst = max(worst, a)
        out[f.name.replace(folder + '_', '')] = round(worst, 1)
    Path('D:/Games/Paldea/temp/XR-tilt-%s.json' % folder).write_text(json.dumps(out, indent=1))
    return out

if __name__ == '__main__':
    r = run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '')
    for k, v in sorted(r.items(), key=lambda x: -x[1])[:12]:
        print(v, k)
    print('clips', len(r))
