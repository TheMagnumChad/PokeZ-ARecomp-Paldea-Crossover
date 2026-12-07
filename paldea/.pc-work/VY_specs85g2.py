"""VY: vhn-85g2 = vhn-85c2 + vy59-grass-cells (16x16 W4V cells on 04_01/05_01, same tufts) + VH_PROFILE over the battle
(12300:13700) + LARECOMP_LOG_PACE=1, to compare the two culling dispatches and the shadow pass with 85c2."""
from pathlib import Path
from LEAD_clone_vh import clone

assert not Path('D:/Games/Paldea/temp/vh/vhn-85g2-spec.json').exists()
print(clone('85c2', '85g2', 'VY 85g2: 85c2 + vy59-grass-cells (W4V_GRASS_CELLS=16 on 04_01/05_01: sets mean ~316/395, max ~3.2k '
            'instead of ~945/10k; same 244,876 + 162,096 tufts, same density; cells stream in at 40 units = SV range). '
            'Expect: grass looks identical near the camera; GPU culling dispatches smaller than 85c2; draws within +-60 '
            'of 85c2 (more, smaller sets resident). Compare [pace] and the profile window with 85c2 run the same way.',
            add=['vy59-grass-cells/vy59-grass-cells.json'], env={'VH_PROFILE': '12300:13700', 'LARECOMP_LOG_PACE': '1'}))
