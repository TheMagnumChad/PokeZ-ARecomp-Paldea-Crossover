"""VY round 97: structure layers measured on VQ's heavy timing spec vhn-96pc (base c2cea37ef2, all p1_vwr0401 scenery
forced, lift, LOG_PACE=1, RENDER_THREAD=0). 96pc itself is the as-is control.
Predicted draws/frame = 96pc's measured value (D) minus static deltas from VY_budget_layers/2 for the court window
(ground scenes resident/streamed at the court: p1_g0401, 0501 resident; 0402, 0502 inside their +-600 boxes):
  vy48 Mesagoza once: 4 copies x ~211 instanced draws -> 1 (kept in p1_g0402): -633 main-pass draws
  vy49 ground parts : 652 parts (W4 store ground on those 4 tiles) -> 396: -256 (also switches those tiles to the
                      vy32 blend/box-UV ground: a look change, not only a cost change)
  vy47 grass dist   : 0 draws (main grass shrinks out at 40 instead of 80 units: fewer pixels/vertices)
  vy50 shadow proxy : -22 shadow-pass draws per cascade (court-tile models only; shadow pass ~1,500 draws)
  vy33 LOD          : 0 draws (25 small models draw LOD1/2 at range: triangles)
  xp-gb-30k         : 0 draws (instance count; draws change only where a cell empties)
"""
from pathlib import Path

from LEAD_clone_vh import clone

LOD, BUD, XP = 'vy33-lod/vy33-lod.json', 'vy46-budget/vy46-budget.json', 'xp-gb-30k/xp-gb-30k.json'
SPECS = [('97a', [LOD], 'draws ~= 96pc (D); fewer triangles on rocks/grass sets/cliff pieces; GPU time down a little'),
         ('97b', [BUD], 'draws ~= D - 890 (main pass) and shadow pass ~ -22 per cascade; Mesagoza far set still visible '
                        'from the court (kept in p1_g0402); court-tile ground shows the vy32 blend'),
         ('97c', [LOD, BUD], 'draws ~= D - 890 as 97b; triangles as 97a'),
         ('97d', [LOD, BUD, XP], 'draws ~= D - 890; instance count at XP 30k: the culling dispatches (30 + 12 ms) fall '
                                 'roughly with the tuft count')]

if __name__ == '__main__':
    for lab, *_ in SPECS:
        assert not Path(f'D:/Games/Paldea/temp/vh/vhn-{lab}-spec.json').exists(), lab
    for lab, add, exp in SPECS:
        print(clone('96pc', lab, f'VY {lab}: 96pc (heavy timing, all scenery forced, LOG_PACE, RENDER_THREAD=0) + '
                    f'{" + ".join(a.split("/")[0] for a in add)}. Predicted: {exp}. Compare [pace] frame times and '
                    f'per-pass draw counts with 96pc.', add=add))
