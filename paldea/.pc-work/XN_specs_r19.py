"""XN round 19: hair-card cut-out direction test. vhn-90h with her one-off layers swapped for the xn-chars-all-01
Nemona subset, plus one xn-haircard layer last (a: discard mask<value, b: discard mask>value)."""
from pathlib import Path
import LEAD_clone_vh as L

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
ONE_OFF = ['xn-face-04', 'xn-vis-01', 'xn-hair-01', 'xn-glint-01', 'xn-eyes-pg02']
for lab, kind in (('88hc1', 'a'), ('88hc2', 'b')):
    for l in (f'vhn-{lab}', f'vhn-{lab}p'):
        assert not (P / 'runs' / l).exists() and not (P / 'unified-za-qa' / l).exists(), l
        assert not (L.VH / f'{l}-spec.json').exists(), l
    print(L.clone('90h', lab, f'XN {lab}: hair-card cut-out direction test {kind.upper()}. vhn-90h with her one-off layers '
                  f'replaced by xn-chars-all-01-nemona + xn-haircard-{kind} (hairup cards on stock tr0005 hair variant with '
                  'cut-out + hair specular; mask R = ' + ('alpha, DiscardValue_R 0.45' if kind == 'a' else '1-alpha, DiscardValue_R 0.55') +
                  '). Pass: ponytail/fringe cards show strand shapes with a hair highlight; fail: cards vanish or turn into '
                  'solid blocks (the other direction is right). f12400-12490, f15700.',
                  drop=ONE_OFF, add=['xn-chars-all-01/xn-chars-all-01-nemona.json', f'xn-haircard-{kind}/xn-haircard-{kind}.json']))
