"""XN round 16: skin-tone alternatives for Nemona, cloned from vhn-88xn (a = xn-chars-06): b = xn-chars-06b
(exponent 0.35, keeps more chroma), c = xn-chars-06c (hue-only: her original lightness and chroma, hue of a)."""
from pathlib import Path
import LEAD_clone_vh as L

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
for lab, layer, what in (('88xnb', 'xn-chars-06b', 'skin exponent 0.35 (between -05 multiply and -06): face constant 0.686,0.501,0.336'),
                         ('88xnc', 'xn-chars-06c', 'skin hue-only: her -05 lightness and chroma, hue of -06: face constant 0.623,0.421,0.221')):
    for l in (f'vhn-{lab}', f'vhn-{lab}p'):
        assert not (P / 'runs' / l).exists() and not (P / 'unified-za-qa' / l).exists(), l
        assert not (L.VH / f'{l}-spec.json').exists(), l
    print(L.clone('88xn', lab, f'XN {lab}: vhn-88xn with xn-chars-06-nemona swapped for {layer}-nemona ({what}). Compare skin '
                  'with 87xn (-05, multiply), 88xn (-06) at f12400-12490 and f15700.',
                  drop=['xn-chars-06-nemona'], add=[f'{layer}/{layer}-nemona.json']))
