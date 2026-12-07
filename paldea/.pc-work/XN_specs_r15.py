"""XN round 15: Nemona teaser on her xn-chars-06 subset (skin tone fit + hair shadow) instead of xn-chars-05's."""
from pathlib import Path
import LEAD_clone_vh as L

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
lab = '88xn'
for l in (f'vhn-{lab}', f'vhn-{lab}p'):
    assert not (P / 'runs' / l).exists() and not (P / 'unified-za-qa' / l).exists(), l
    assert not (L.VH / f'{l}-spec.json').exists(), l
print(L.clone('87xn', lab, 'XN 88xn: vhn-87xn with xn-chars-05-nemona swapped for xn-chars-06-nemona: skin tone fitted to '
              "SV's own blend (face sRGB 0.79,0.50,0.36 -> 0.82,0.60,0.47; light tan, not deep orange), hair shadow neutral "
              '0.45 instead of near-black. Compare her face/arms and hair shade with 87xn.',
              drop=['xn-chars-05-nemona'], add=['xn-chars-06/xn-chars-06-nemona.json']))
