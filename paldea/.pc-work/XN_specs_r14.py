"""XN round 14: Nemona teaser on her own subset of xn-chars-05 (20 files, 4.25 MB) instead of the whole layer."""
from pathlib import Path
import LEAD_clone_vh as L

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
lab = '87xn'
for l in (f'vhn-{lab}', f'vhn-{lab}p'):
    assert not (P / 'runs' / l).exists() and not (P / 'unified-za-qa' / l).exists(), l
    assert not (L.VH / f'{l}-spec.json').exists(), l
print(L.clone('85xr', lab, 'XN 87xn: vhn-85xr with the whole xn-chars-02 layer swapped for Nemona\'s 20-file subset of '
              'xn-chars-05 (xn-chars-05-nemona.json): adds detail-normal grain, neutral cloth shadows (shirt grey not '
              'lavender, shorts orange not mauve in shade), white teeth/mouth shade, white glint. Compare with 85xr.',
              drop=['xn-chars-02'], add=['xn-chars-05/xn-chars-05-nemona.json']))
