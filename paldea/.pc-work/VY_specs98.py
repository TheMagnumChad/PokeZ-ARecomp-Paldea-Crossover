"""VY round 98 (per-draw host cost; draws/frame predictions relative to 97c's measured value D97c):
  98a = 97c + vy53-placeholder + vy54-ground-tile   (ground: one mesh per layer pair per tile; empty-model risk)
  98c = 97c + vy53-placeholder + vy52-ground-shared (safe fallback: one material file per tile, sub-meshes kept)
  98b = 89a (streamed scenery, LOD restored) with vy5 split-res -> vy51-far-ground (ground box 600 -> 350)
"""
from pathlib import Path

from LEAD_clone_vh import clone

PH, TILE, SHARED, FAR = ('vy53-placeholder/vy53-placeholder.json', 'vy54-ground-tile/vy54-ground-tile.json',
                         'vy52-ground-shared/vy52-ground-shared.json', 'vy51-far-ground/vy51-far-ground.json')
SPECS = [('98a', '97c', [], [PH, TILE], 'PRED_A'), ('98c', '97c', [], [PH, SHARED], 'PRED_C'),
         ('98b', '89a', ['vy5-overlay'], [FAR], 'PRED_B')]
PRED = {}

if __name__ == '__main__':
    import json, sys
    PRED.update(json.loads(sys.argv[1]) if sys.argv[1:] else {})
    for lab, *_ in SPECS:
        assert not Path(f'D:/Games/Paldea/temp/vh/vhn-{lab}-spec.json').exists(), lab
    for lab, src, drop, add, key in SPECS:
        print(clone(src, lab, f'VY {lab}: {src} {"- " + ",".join(drop) + " " if drop else ""}+ '
                    f'{" + ".join(a.split("/")[0] for a in add)}. Predicted: {PRED.get(key, "")}', drop=drop, add=add))
