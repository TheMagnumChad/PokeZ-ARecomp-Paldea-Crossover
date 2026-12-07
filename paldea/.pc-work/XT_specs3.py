"""XT round 3: specs vhn-93* on xt-daynight-03 (replace 92ln/92le/92lh, which used the misread xt-daynight-02). Static.
Usage: XT_specs3.py
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XT_daynight as X  # noqa: E402
import XT_specs2 as X2  # noqa: E402
import LEAD_clone_vh as C  # noqa: E402

L = 'xt-daynight-03/xt-daynight-03.json|'
NIGHT_CAPS = [3100, 8900] + list(range(9600, 17101, 600))
ARMS = (
    ('93sn', 'xt-noon-1030-01', X.PALDEA_INPUT, [3100, 8900, 9600, 10800, 12000, 14400, 16800], L + 'sv',
     'XT3 sv (Violet probe/sun/tonemap/sky/fog as shipped) at ~12:05-14:00. Replaces 92ln.'),
    ('93se', 'xt-dusk-1735-01', X.PALDEA_INPUT, X.CROSS, L + 'sv',
     'XT3 sv across dusk 19:10-21:00 (moon 4.0, neutral 0.5 ambient). Replaces 92le/92lh.'),
    ('93ne', X2.EVE[0], X2.PAN_INPUT, X2.PAN_CAPS, L + 'sv-night',
     'XT3 sv-night (night ambient floor 0.7, moon tint) 19:30 -> 21:40 with camera pans: character/Pokemon '
     'readability at night; compare 93se.'),
)

out = []
for dst, seed, inp, caps, layer, purpose in ARMS:
    lab = f'vhn-{dst}'
    assert not (C.VH / f'{lab}-spec.json').exists() and not (X.PRIVATE / 'unified-za-qa' / lab).exists() \
        and not (X.PRIVATE / 'runs' / lab).exists(), f'{lab} used'
    sp = Path(C.clone('73t4', dst, purpose, add=(layer,), env={'VH_SEED': seed}))
    s = json.loads(sp.read_text())
    pp = Path(s['command'][-1])
    plan = json.loads(pp.read_text())
    plan.update(input=inp, capture_frames=caps, supplied_save_seed=seed)
    pp.write_text(json.dumps(plan))
    out.append(sp.as_posix())
Path('D:/Games/Paldea/temp/xt-new-specs3.txt').write_text('\n'.join(out) + '\n')
print('\n'.join(out))
