"""Lead-only W12 -03b tables worker (W12's Blender Python + Lumiose Toolkit). Called by W12_build_03b.py.

Reads the five form tables of the sealed W12 -03, applies the frozen plan and writes them to a private
directory: SV personal rows replace Pikachu placeholders, the W22 forms get SV personal rows plus catalog,
model-param, movement and Alpha rows aliasing their SV render model, and CS form rows get their base form's
national number. Every other row must read back unchanged.
"""
import copy
import json
from pathlib import Path
import sys

import W12_port as P
import W12_svpersonal as SVP
from W12_forms_03_worker import TABLES, insert_forms, sv_form, za_form


zm, pm = P.zm, P.pm
FIELDS = {'types': ('f3', 'f4'), 'abilities': ('f5', 'f6', 'f7')}


def canonical(row):
    return json.dumps(row, sort_keys=True)


def check_against_sv(row, want, key):
    """flatc omits default (0) scalars; the plan's raw walk reports an absent type as None."""
    stats = row.get('f20') or {}
    stats = [stats[k] for k in sorted(stats)] if isinstance(stats, dict) else list(stats)
    got = {'types': [row.get(f) or 0 for f in FIELDS['types']],
           'abilities': [row.get(f) or 0 for f in FIELDS['abilities']], 'stats': stats}
    expected = dict(want, types=[t or 0 for t in want['types']])
    if got != expected:
        raise ValueError(f'{key}: converted row {got} differs from SV {expected}')


def tables(plan, dest):
    base_03 = Path(plan['baseline'].get('path', ''))
    if plan['baseline'].get('mod') != 'w12-sv-pokemon-03' or plan.get('dry') or base_03.name != 'w12-sv-pokemon-03':
        raise ValueError('-03b tables need a frozen plan on the sealed W12 -03')
    baseline = zm.Mod(str(base_03))
    output = zm.Mod(str(dest))
    data = {rel: pm.load(P.ROOT, baseline, rel) for rel in TABLES}
    personal, catalog, model_param, movement, alpha = [data[rel][0] for rel in TABLES]
    before = {za_form(r): canonical(r) for r in personal['entries']}
    catalog_before = [canonical(r) for r in catalog['table']]
    sv_rows = {(r['species']['species_index'], r['species'].get('species_form', 0)): r
               for r in SVP.decode_sv(work=dest, schema_output=dest)}
    mapping = {int(k): v for k, v in plan['remap'].items()}
    usable, _ = pm.usable_moves(P.ROOT)
    at = {za_form(r): i for i, r in enumerate(personal['entries'])}
    present = {za_form(r)[0] for r in personal['entries'] if r.get('is_present')}

    def convert(sv_key, template):
        # W12 rule (W12_port.restore_evolutions): keep only evolutions to species present in the game.
        row = SVP.convert(sv_rows[sv_key], template, usable, mapping)
        row['evo_table'] = [e for e in row['evo_table'] if e.get('species') in present]
        return row

    # 1. Placeholder rows: the row's own species struct supplies the Z-A-only words; every plain field is SV's.
    for item in plan['regenerate']:
        key, sv_key = tuple(item['target']), tuple(item['sv'])
        template = personal['entries'][at[key]]
        row = convert(sv_key, template)
        row['species'].update(species_index=key[0], species_form=key[1])
        personal['entries'][at[key]] = row

    # 2. W22 forms on an existing render model.
    new_personal, new_catalog, targets = [], [], set()
    catalog_at = {}
    for r in catalog['table']:
        catalog_at.setdefault(sv_form(r)[:2], []).append(r)
    for item in plan['add']:
        slot, form = key = tuple(item['target'])
        alias = (slot, item['alias_form'])
        template = personal['entries'][at[alias]]
        row = convert(tuple(item['sv']), template)
        row['species'].update(species_index=slot, species_form=form, f2=item['national'])
        for field in ('f2', 'f17'):
            if field in template:
                row[field] = template[field]
        new_personal.append(row)
        targets.add(key)
        sources = [r for r in catalog_at.get(alias, []) if r['model_path'] == item['model']]
        if len(sources) != 1:
            raise ValueError(f'{key}: expected one catalog row on {item["model"]}')
        visual = copy.deepcopy(sources[0])
        visual['species_info'] = dict(visual['species_info'], species=slot, form=form)
        new_catalog.append(visual)
    if any(sv_form(r)[:2] in targets for r in catalog['table']):
        raise ValueError('-03b target collides with an existing resource row')
    personal['entries'] = insert_forms([r for r in personal['entries'] if za_form(r) not in targets],
                                       za_form, new_personal)
    catalog['table'] = insert_forms(catalog['table'], sv_form, new_catalog)

    # 3. National number (species struct word 2) of CS form rows follows the base form, as in every stock form row.
    by_key = {za_form(r): r for r in personal['entries']}
    for item in plan['national']:
        row = by_key[tuple(item['target'])]
        if row['species'].get('f2') != item['have']:
            raise ValueError(f'{item["target"]}: national number is {row["species"].get("f2")}, plan says {item["have"]}')
        row['species']['f2'] = item['want']

    # Size and movement keys, and the Alpha move, copy the aliased form (or the base form).
    alias_of = {tuple(i['target']): i['alias_form'] for i in plan['add']}
    for table, dev_key, form_key in ((model_param, 'devId', 'formId'), (movement, 'devNo', 'formNo')):
        def group_key(group):
            r = group['root'][0]
            return r.get(dev_key, 0), r.get(form_key, 0)

        rows = table['values']
        existing = {(r.get(dev_key, 0), r.get(form_key, 0)): r for g in rows for r in g['root'] if not r.get('sex')}
        additions = []
        for slot, form in sorted(targets - existing.keys()):
            source = existing.get((slot, alias_of[(slot, form)])) or existing[(slot, 0)]
            additions.append({'root': [dict(source, **{form_key: form})]})
        table['values'] = insert_forms(rows, group_key, additions)
    for r in alpha['root']:
        slot = r.get('devNo', 0)
        forms = r.get('formTableList') or []
        for (s, form) in sorted(targets):
            if s != slot or any(f.get('formNo', 0) == form for f in forms):
                continue
            src = next((f for f in forms if f.get('formNo', 0) == alias_of[(s, form)] and f.get('wazaNo')), None) or \
                next((f for f in forms if not f.get('formNo') and f.get('wazaNo')), None)
            if src is not None:
                forms.append({'formNo': form, 'wazaNo': src['wazaNo']})
                r['formTableList'] = forms

    for rel, (rows, schema) in data.items():
        pm.save(output, rel, rows, schema)

    # Read back: every planned row matches SV, every other personal and catalog row is unchanged.
    check_personal, _ = pm.load(P.ROOT, output, pm.PERSONAL)
    check_catalog, _ = pm.load(P.ROOT, output, pm.CATALOG)
    after = {za_form(r): r for r in check_personal['entries']}
    for item in plan['regenerate'] + plan['add']:
        key = tuple(item['target'])
        if not after.get(key, {}).get('is_present'):
            raise ValueError(f'{key}: row missing after read-back')
        check_against_sv(after[key], item['want'], key)
    for item in plan['national']:
        if after[tuple(item['target'])]['species'].get('f2') != item['want']:
            raise ValueError(f'{item["target"]}: national number did not round-trip')
    touched = {tuple(i['target']) for i in plan['regenerate'] + plan['add'] + plan['national']}
    unchanged = 0
    for key, text in before.items():
        if key in touched:
            continue
        if canonical(after.get(key)) != text:
            raise ValueError(f'-03b changed an unplanned personal row {key}')
        unchanged += 1
    new_rows = {sv_form(r)[:2]: r for r in check_catalog['table'] if sv_form(r)[:2] in targets}
    rest = [canonical(r) for r in check_catalog['table'] if sv_form(r)[:2] not in targets]
    if rest != catalog_before or {k: r['model_path'] for k, r in new_rows.items()} != \
            {tuple(i['target']): i['model'] for i in plan['add']}:
        raise ValueError('-03b catalog failed read-back')
    for leftover in ('sv_personal.fbs',):
        (dest / leftover).unlink(missing_ok=True)
    (dest / 'tables-report.json').write_text(json.dumps({
        'regenerated': [i['target'] for i in plan['regenerate']], 'added': sorted(map(list, targets)),
        'national': [i['target'] for i in plan['national']], 'unchanged_rows': unchanged}, indent=1), encoding='utf-8')


if __name__ == '__main__':
    command, destination, *args = sys.argv[1:]
    if command != 'tables':
        raise ValueError(command)
    tables(json.loads(Path(args[0]).read_bytes()), Path(destination))
