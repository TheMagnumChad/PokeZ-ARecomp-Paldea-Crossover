"""XN round 21: blink/mouth test on the composed layer: vhn-90h5 + xn-bake-05 (bake on all-03) mounted last."""
from pathlib import Path
import LEAD_clone_vh as L

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
lab = '83xb2'
assert not (P / 'runs' / f'vhn-{lab}').exists() and not (P / 'unified-za-qa' / f'vhn-{lab}').exists()
assert not (L.VH / f'vhn-{lab}-spec.json').exists()
print(L.clone('90h5', lab, 'XN 83xb2: vhn-90h5 + xn-bake-05 after xn-chars-all-03 (RZ face bake: blink + mouth01-03 clips, '
              'tracl masks, rz skin; bake LOD0 mesh with VisibilityShapes stripped; all-03 materials kept). Pass: '
              'eyelids close on blink, mouth moves on talk lines, brows/lashes still drawn, no regressions vs 90h5.',
              add=['xn-bake-05/xn-bake-05.json']))
