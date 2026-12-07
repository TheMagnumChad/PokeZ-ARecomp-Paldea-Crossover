"""XN round 9: two specs cloned from vhn-82f. Both append one XN layer LAST, so its single material file wins over
xn-hair-01/xn-glint-01 (which clashed in 82f: glint's trmtr, built from face-04 alone, overrode the hair cut-out)."""
from pathlib import Path
import LEAD_clone_vh as L

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
JOBS = [
    ('83xb', 'XN 83xb: vhn-82f + xn-bake-04 (RZ face bake with rz-only face clips and masks + eye glint restored on the '
             "bake's own buffers + one material file: face-04 iris, hairup cut-out, glint) + tp-lipsync on. See f15400-16000: "
             'lids closed in some capture, mouth shape changes while her line types, glint and iris as 82f, fringe card '
             'tips cut.', ['xn-bake-04/xn-bake-04.json'], {'LARECOMP_TP_LIPSYNC': 'on'}),
    ('83xs', 'XN 83xs: vhn-82f + xn-skin-01 (material file = face-04 + hairup cut-out + glint, plus skin OcclusionStrength '
             '1.3 -> 3.6 and NormalHeight 1 -> 1.7 on face/arm skin). See f15700: visible soft shading in the eye '
             'sockets, beside the nose, under the lower lip and along the jaw/neck; fringe card tips cut.',
     ['xn-skin-01/xn-skin-01.json'], {}),
]
for lab, purpose, add, env in JOBS:
    for l in (f'vhn-{lab}', f'vhn-{lab}p'):
        assert not (P / 'runs' / l).exists() and not (P / 'unified-za-qa' / l).exists(), l
        assert not (L.VH / f'{l}-spec.json').exists(), l
    print(L.clone('82f', lab, purpose, add=add, env=env))
