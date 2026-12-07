"""XN round 25: test spec for the route-trainer sv stage (xn-generic-variants-route-01) over the tf22 W6T stage.
Clones the W6T trio control (Area One start, seed lumiose-open-01) into a W24 -sv control (W24_sv_run.py).
    XN_route_spec.py   -> XN_xn-route-a01-tf22.json + -spec.json (refuses overwrite)"""
import json
from pathlib import Path

H = Path(__file__).resolve().parent
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
LABEL = 'xn-rt-a01'

c = json.loads((H / 'W6T_w6t-trio-a02-t1-tf8.json').read_text())
s = json.loads((H / 'W6T_w6t-trio-a02-t1-tf8-spec.json').read_text())
cp, sp = H / f'XN_{LABEL}.json', H / f'XN_{LABEL}-spec.json'
assert not cp.exists() and not sp.exists()
base = dict(c.pop('w6t_ingredient'))
base['w6t'] = 'paldea-w6t-trainers-03-t1-f3-tf22'
base.pop('fix8', None)
c['label'] = LABEL
c['w24_sv_ingredient'] = {'base_key': 'w6t_ingredient', 'base_layer': 'W6T_trainers', 'base': base,
                          'sv': 'xn-generic-variants-route-01'}
label = ('paldea-unified-za-' + LABEL) if s['label'].startswith('paldea-unified-za-') else LABEL
for d in ('runs', 'unified-za-qa'):
    assert not (PRIV / d / label).exists() and not (PRIV / d / LABEL).exists(), label
cp.write_text(json.dumps(c, indent=1))
spec = dict(s, label=label,
            purpose='XN route variants: tf22 route trainers with sv stage xn-generic-variants-route-01 (SV variant pick '
                    'per trainer; packs rel-03 + xn-chars-all-03). W6T trio start in South Province Area One (seed '
                    'lumiose-open-01): Preschooler (area01 sch_infant_m, SV race01, template 4467) at the start, Janitor '
                    '(cleaning, SV race00, template 4103) 62 m south; camera turns as the trio runs. SEE: SV characters '
                    'instead of stock stand-ins, Preschooler skin lighter than the Janitor, brows/lashes/irises drawn.',
            command=[s['command'][0], '-B', (H / 'W24_sv_run.py').as_posix(), cp.as_posix(),
                     '--stock', '--doubles', 'skip', '--w12', '03b', '--tf22'])
sp.write_text(json.dumps(spec, indent=1))
print(sp.as_posix())
