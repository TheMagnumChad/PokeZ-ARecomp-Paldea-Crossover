"""XN round 6: one single-change spec cloned from vhn-72b (lead's stable teaser config): xn-face-03 -> xn-face-04."""
from pathlib import Path
import LEAD_clone_vh as L

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
for lab in ('vhn-73xa', 'vhn-73xap'):
    assert not (P / 'runs' / lab).exists() and not (P / 'unified-za-qa' / lab).exists(), lab
    assert not (L.VH / f'{lab}-spec.json').exists(), lab
print(L.clone('72b', '73xa', 'XN 73xa: vhn-72b with ONE change, xn-face-03 -> xn-face-04 (= face-03 + SV iris emission folded '
              'into the eye layer colours: warmer orange-brown iris, brighter gold ring). See frame_15700 eyes.',
              drop=['xn-face-03'], add=['xn-face-04/xn-face-04.json']))
