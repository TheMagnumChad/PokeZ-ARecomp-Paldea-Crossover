"""XR12: safety check of xr-mat-masks-all-01*: a whitened layer mask applies layers 1-4 everywhere, so any whitened
material whose layer values are not neutral (BaseColorLayerN != white, EmissionIntensityLayerN > 0, MetallicLayerN > 0,
ShadowingColorLayerN differing between layers) would change colour/glow over the whole body. Lists those.
Usage (W12_env.PYTHON): XR_mat_masks_check.py NAME"""
import json, re, sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
zm, pm = W12_env.toolkit()
root = Path('D:/Games/Paldea/pc-agent-20261114/private') / sys.argv[1] / 'romfs'
bad, n = Counter(), 0
ex = {}
for p in sorted(root.rglob('*.trmtr')):
    folder = p.parent.name
    for m in json.loads(zm.to_json(str(p), pm.TRMTR))['Materials']:
        if not any(t['Name'] == 'LayerMaskMap' and t['File'] == f'{folder}_white_msk.bntx' for t in m.get('Textures', [])):
            continue
        n += 1
        f = {q['Name']: q.get('Value', 0.0) for q in m.get('FloatParams', [])}
        v = {q['Name']: tuple(round(q['Value'].get(c, 0.0), 3) for c in 'XYZ') for q in m.get('Vec4fParams', [])}
        why = []
        if any(v.get(f'BaseColorLayer{i}', (1, 1, 1)) != (1, 1, 1) for i in range(1, 5)):
            why.append('BaseColorLayer')
        if any(f.get(f'EmissionIntensityLayer{i}', 0) > 0 for i in range(1, 5)):
            why.append('EmissionIntensityLayer')
        if any(f.get(f'MetallicLayer{i}', 0) > 0 for i in range(1, 5)):
            why.append('MetallicLayer')
        if len({v.get(f'ShadowingColorLayer{i}') for i in range(1, 5)}) > 1:
            why.append('ShadowingColorLayer differ')
        for w in why:
            bad[w] += 1
            ex.setdefault(w, []).append(f"{p.name}:{m['Name']}")
print(sys.argv[1], n, 'whitened materials; non-neutral:', dict(bad))
for w, e in ex.items():
    print(' ', w, len(e), e[:6])
