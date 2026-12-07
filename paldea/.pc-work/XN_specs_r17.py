"""XN round 17: Nemona teaser on xn-chars-07 (tone rule off) = vhn-87xn with the -07 Nemona subset."""
from pathlib import Path
import LEAD_clone_vh as L

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
lab = '88xn7'
for l in (f'vhn-{lab}', f'vhn-{lab}p'):
    assert not (P / 'runs' / l).exists() and not (P / 'unified-za-qa' / l).exists(), l
    assert not (L.VH / f'{l}-spec.json').exists(), l
print(L.clone('87xn', lab, 'XN 88xn7: vhn-87xn with xn-chars-05-nemona swapped for xn-chars-07-nemona: same as -05 (no '
              'skin-tone rule) plus the hair-shadow fix (hair shade dark grey, not near-black). Skin must match 87xn.',
              drop=['xn-chars-05-nemona'], add=['xn-chars-07/xn-chars-07-nemona.json']))
