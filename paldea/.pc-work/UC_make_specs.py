"""Generate the UC plans/specs from the QD ones (static)."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent


def load(n):
    return json.loads((H / n).read_text(encoding='utf-8'))


def dump(n, o):
    (H / n).write_text(json.dumps(o, indent=2) + '\n', encoding='utf-8')


def spec(label, plan, purpose):
    s = load('QD_ogerpon-a01-spec.json')
    s['label'] = label
    s['purpose'] = purpose
    s['command'][2] = str(H / 'UC_run.py').replace('\\', '/')
    s['command'][3] = str(H / plan).replace('\\', '/')
    dump(plan.replace('.json', '-spec.json'), s)


for m in ('teal', 'wellspring', 'hearthflame', 'cornerstone'):
    p = load('QD_ogerpon-a01.json')
    label = f'uc-og-{m}-a01'
    p['label'], p['w22_ingredient'] = label, f'lead2-{m}+wz1'
    dump(f'UC_og-{m}-a01.json', p)
    spec(label, f'UC_og-{m}-a01.json',
         f'Visual QA on za-mh-39 (sealed W12 -03b + QB + UC Ogerpon textures): {m} Ogerpon, then its Embody Aspect Tera '
         'form on the mask model. Review the captured frames for mask model, textures and Tera crystal effect.')
p = load('QD_terapagos-a01.json')
p['label'] = 'uc-terapagos-a01'
dump('UC_terapagos-a01.json', p)
spec('uc-terapagos-a01', 'UC_terapagos-a01.json',
     'Visual QA on za-mh-39 (sealed W12 -03b + QB + UC textures): Terapagos Normal, Tera Shift (Terastal), Teraform Zero '
     '(Stellar). Review the captured frames for the three models.')
print('ok')
