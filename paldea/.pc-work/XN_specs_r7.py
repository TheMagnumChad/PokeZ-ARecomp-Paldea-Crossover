"""XN round 7: three single-change specs cloned from vhn-73xa (72b stack + xn-face-04)."""
from pathlib import Path
import LEAD_clone_vh as L

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
JOBS = [
    ('74xh', 'XN 74xh: vhn-73xa + xn-hair-01 (hairup fringe/ponytail cards on the stock alpha-test pad02 template, SV '
             'DiscardValue 0.45). See f15700: soft strand-shaped fringe and hairline edges instead of the jagged blocks.',
     ['xn-hair-01/xn-hair-01.json'], {}),
    ('74xg', 'XN 74xg: vhn-73xa + xn-glint-01 (SV eyelight quads restored on an alpha-tested, unshaded material). See '
             'f15700: a small white glint in the upper iris of each eye.', ['xn-glint-01/xn-glint-01.json'], {}),
    ('74xb', 'XN 74xb: vhn-73xa + xn-bake-03 (RZ face joint bake, rz-only face clips, .tracl masks list the baked joints) '
             '+ tp-lipsync on. See f15400-16000: lids closed in some capture, mouth shapes change while her line types.',
     ['xn-bake-03/xn-bake-03.json'], {'LARECOMP_TP_LIPSYNC': 'on'}),
]
for lab, purpose, add, env in JOBS:
    for l in (f'vhn-{lab}', f'vhn-{lab}p'):
        assert not (P / 'runs' / l).exists() and not (P / 'unified-za-qa' / l).exists(), l
        assert not (L.VH / f'{l}-spec.json').exists(), l
    print(L.clone('73xa', lab, purpose, add=add, env=env))
