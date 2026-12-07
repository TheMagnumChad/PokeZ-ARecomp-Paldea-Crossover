"""XR11: Sprigatito washed-out fix (PROPOSAL layer; static; inferred cause, needs a run).
Cause: SV draws Sprigatito's fur with the SSS shader (SSSMaskMap body_msk, RoughnessMap, SubsurfaceColor 0.2). The W12
converter rebuilt it as Z-A IkCharacter from its generic template: RimLightMaskMap = white_msk (rim light 0.8 over the
whole silhouette) and LayerMaskMap = black_msk (no layer, so the shadow side takes ShadowingColor white instead of
the tinted ShadowingColorLayer). Z-A's own fur bodies (Pikachu, Eevee, Chikorita) carry an authored *_rim_msk and a
*_lym layer mask. Textures are byte-identical to SV and the same BC7 sRGB format as Z-A's: not a colour-space fault.
Fix (texture references only; NumMaterialLayer, shader switches and values untouched, so no new shader combination):
  -01  body materials: LayerMaskMap -> white_msk (all layers on: tinted shadows, layer colours are all white
       multipliers so the albedo is unchanged), RimLightMaskMap -> black_msk (no full-body rim).
  -01l LayerMaskMap only (rim kept), for an A/B.
Base: the served trmtr (xr-w12-eyes-01 = eye glow fix); mount after xr-first-areas-01.
Usage (W12_env.PYTHON): XR_spr_mat.py"""
import hashlib, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
zm, pm = W12_env.toolkit()
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
BASE = PRIV / 'xr-w12-eyes-01/romfs'
RELS = ['ik_pokemon/data/pm1010/pm1010_00_00/pm1010_00_00.trmtr', 'ik_pokemon/data/pm1010/pm1010_00_00/pm1010_00_00_rare.trmtr']
SWAP = {'xr-spr-mat-01': {'LayerMaskMap': 'pm1010_00_00_white_msk.bntx', 'RimLightMaskMap': 'pm1010_00_00_black_msk.bntx'},
        'xr-spr-mat-01l': {'LayerMaskMap': 'pm1010_00_00_white_msk.bntx'}}

for name, swap in SWAP.items():
    out = PRIV / name
    assert not out.exists(), out
    man = {}
    for rel in RELS:
        d = json.loads(zm.to_json(str(BASE / rel), pm.TRMTR))
        n = 0
        for m in d['Materials']:
            if not m['Name'].startswith('body'):
                continue
            for t in m['Textures']:
                if t['Name'] in swap:
                    t['File'], n = swap[t['Name']], n + 1
        dst = out / 'romfs' / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        zm.from_json(json.dumps(d), pm.TRMTR, str(dst))
        back = json.loads(zm.to_json(str(dst), pm.TRMTR))
        assert back == d, 'round trip'
        b = dst.read_bytes()
        man[rel] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
        print(name, rel.split('/')[-1], n, 'texture refs swapped')
    mj = json.dumps({'source': 'XR_spr_mat.py', 'proposal': True, 'mount_after': ['xr-first-areas-01'], 'files': man}, indent=1)
    (out / f'{name}.json').write_text(mj)
    print(out, 'sha256', hashlib.sha256(mj.encode()).hexdigest())
