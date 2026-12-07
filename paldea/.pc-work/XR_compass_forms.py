"""XR14: the 9 personal-only forms Compass adds (request temp/vt/requests/port-compass-forms-remap.md), as a NEW
remap revision (W12_remap*.py and species-remap-01.json untouched).
Compass ships no model for any of them, so each form reuses its base form's model: catalogue row = the slot's form-0
entry with the form set (same model folder); personal row = the Compass (writers-applied) SV row converted with
W12_svpersonal.convert onto the slot's form-0 Z-A row; size/movement rows and alpha move as W18_custom adds forms.
Z-A form ids: the SV form id unless Z-A already uses it for that species (678-2 = Mega Meowstic), then the first
free id after every form Z-A or the mod already has for the species.
  XR_compass_forms.py plan    (static) -> private/w12/species-remap-02.json + species-remap-forms-02.json (plan);
                              ids checked against stock Z-A + the sealed 03-c mod's personal and catalogue
  XR_compass_forms.py apply   (chain only: W12_MOD must name a scratch mod, after W12_remap_forms in the 03c step)
Run with W12_env.PYTHON."""
import json, os, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402,F401
import W12_port as P  # noqa: E402
import W12_remap as R  # noqa: E402

zm, pm = P.zm, P.pm
FORMS = ['134-1', '197-1', '470-1', '471-1', '471-2', '547-1', '678-2', '908-1', '1002-1']
SEALED = Path('D:/Games/Paldea/shared-build/store/cand/w12-sv-pokemon-03-c@fca38c620b')
REMAP2 = P.PRIVATE / 'species-remap-02.json'
FORMS2 = P.PRIVATE / 'species-remap-forms-02.json'


def used_forms(mod, slot):
    za, _ = pm.load(P.ROOT, mod, pm.PERSONAL)
    cat, _ = pm.load(P.ROOT, mod, pm.CATALOG)
    f = {r['species']['species_form'] for r in za['entries'] if r['species']['species_index'] == slot}
    f |= {r['species_info'].get('form', 0) for r in cat['table'] if r['species_info'].get('species') == slot}
    return f, cat


def plan():
    r1 = json.loads(R.REMAP.read_text(encoding='utf-8'))
    mapping = {int(k): v for k, v in r1['map'].items()}
    mod = zm.Mod(str(SEALED))
    rows = {}
    for key in FORMS:
        dev, form = (int(x) for x in key.split('-'))
        slot = mapping.get(dev, dev)
        used, cat = used_forms(mod, slot)
        zf = form if form not in used else max(used) + 1
        base = next(e for e in cat['table'] if e['species_info'].get('species') == slot
                    and not e['species_info'].get('form') and not e['species_info'].get('gender'))
        rows[key] = {'sv': key, 'za': f'{slot}-{zf}', 'za_forms_before': sorted(used),
                     'model': base['model_path'].split('/')[1], 'remapped': zf != form,
                     'personal_from': f'Compass writers-applied SV row {key} (W12_svpersonal.convert, template {slot}-0)'}
        print(f"{key:7} -> {slot}-{zf:<3} model {rows[key]['model']}  Z-A forms before {sorted(used)}")
    r2 = dict(r1, about='Violet dev number -> Z-A species slot (W12_remap.py) + Compass personal-only forms (XR_compass_forms.py)',
              compass_forms={k: v['za'] for k, v in rows.items()})
    REMAP2.write_text(json.dumps(r2, indent=1, ensure_ascii=False), encoding='utf-8')
    FORMS2.write_text(json.dumps({'about': 'XR_compass_forms.py: Compass personal-only forms on their base model',
                                  'base': str(SEALED), 'forms': rows}, indent=1, ensure_ascii=False), encoding='utf-8')
    print(REMAP2, FORMS2)


def apply():
    import W12_svpersonal as SVP
    import W18_custom as C
    assert 'scratch' in P.MOD_NAME, 'apply only on a scratch W12 mod (W12_MOD), inside the 03c chain step'
    plan_rows = json.loads(FORMS2.read_text(encoding='utf-8'))['forms']
    mapping = {int(k): v for k, v in json.loads(REMAP2.read_text(encoding='utf-8'))['map'].items()}
    mod = zm.Mod(str(P.MOD_DIR))
    sv_by = {(r['species']['species_index'], r['species']['species_form']): r for r in SVP.decode_sv()}
    usable, _ = pm.usable_moves(P.ROOT)
    for key, rep in plan_rows.items():
        dev, form = (int(x) for x in key.split('-'))
        slot, zf = (int(x) for x in rep['za'].split('-'))
        used, cat = used_forms(mod, slot)
        assert zf not in used, f'{key}: Z-A form {zf} already used in {P.MOD_NAME}; rerun plan'
        za, sch, at = C.rows_by(mod)
        row = SVP.convert(sv_by[(dev, form)], za['entries'][at[(slot, 0)]], usable, mapping)
        row['species']['species_index'], row['species']['species_form'] = slot, zf
        tmpl = za['entries'][at[(slot, 0)]]
        row['species']['f2'] = tmpl['species'].get('f2', slot)
        for k in ('f2', 'f17'):
            if k in tmpl:
                row[k] = tmpl[k]
        row['is_present'] = True
        za['entries'].insert(max(i for (s, _), i in at.items() if s == slot) + 1, row)
        pm.save(mod, pm.PERSONAL, za, sch)
        base = next(e for e in cat['table'] if e['species_info'].get('species') == slot
                    and not e['species_info'].get('form') and not e['species_info'].get('gender'))
        C.catalog_entry(mod, slot, zf, base['model_path'].split('/')[1], base)
        C.form_params(mod, slot, zf)
        rep['alpha_move'] = C.alpha_form(mod, slot, zf, None)
        za, _, at = C.rows_by(mod)
        rep['applied'] = (slot, zf) in at
        print(key, '->', rep['za'], 'ok' if rep['applied'] else 'ERR')
    out = json.loads(FORMS2.read_text(encoding='utf-8'))
    out['forms'], out['applied_to'] = plan_rows, P.MOD_NAME
    FORMS2.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    {'plan': plan, 'apply': apply}[sys.argv[1]]()
