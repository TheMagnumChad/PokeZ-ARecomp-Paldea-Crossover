"""XN round 11: Nemona on the roll-out layer. vhn-84c with xn-face-04 / xn-vis-01 / xn-hair-01 / xn-glint-01 /
xn-eyes-pg02 replaced by xn-chars-02 (appended; must come after vy16-pg-02, whose uncapped look-at it overrides)."""
from pathlib import Path
import LEAD_clone_vh as L

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
lab = '85xr'
for l in (f'vhn-{lab}', f'vhn-{lab}p'):
    assert not (P / 'runs' / l).exists() and not (P / 'unified-za-qa' / l).exists(), l
    assert not (L.VH / f'{l}-spec.json').exists(), l
print(L.clone('84c', lab, 'XN 85xr: vhn-84c with her one-off layers (xn-face-04, xn-vis-01, xn-hair-01, xn-glint-01, '
              'xn-eyes-pg02) swapped for the roll-out layer xn-chars-02. Same mesh, buffers and look-at bytes as 84c; '
              'differences: fringe/ponytail cards cut (lost to a layer clash in 84c), skin AO/relief lift, eye/hair '
              'texture internal names renamed. Compare with 84b/84c frames.',
              drop=['xn-face-04', 'xn-vis-01', 'xn-hair-01', 'xn-glint-01', 'xn-eyes-pg02'],
              add=['xn-chars-02/xn-chars-02.json']))
