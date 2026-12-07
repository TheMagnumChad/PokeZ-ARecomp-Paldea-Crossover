"""XN round 20: clean teaser base on the composed character layer: vhn-90h with her five one-off layers replaced by
the xn-chars-all-03 Nemona subset (appended, i.e. after vy16-pg-02), no hair-card layer."""
from pathlib import Path
import LEAD_clone_vh as L

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
lab = '90h5'
for l in (f'vhn-{lab}', f'vhn-{lab}p'):
    assert not (P / 'runs' / l).exists() and not (P / 'unified-za-qa' / l).exists(), l
    assert not (L.VH / f'{l}-spec.json').exists(), l
print(L.clone('90h', lab, 'XN 90h5: vhn-90h with xn-face-04, xn-vis-01, xn-hair-01, xn-glint-01, xn-eyes-pg02 replaced by '
              'xn-chars-all-03-nemona (same mesh/buffers/look-at bytes; material file = face-04 + the hair cut-out that '
              'xn-glint-01 dropped in 90h + glint + neutral cloth/hair shade, white glint, mouth). Compare with 90h.',
              drop=['xn-face-04', 'xn-vis-01', 'xn-hair-01', 'xn-glint-01', 'xn-eyes-pg02'],
              add=['xn-chars-all-03/xn-chars-all-03-nemona.json']))
