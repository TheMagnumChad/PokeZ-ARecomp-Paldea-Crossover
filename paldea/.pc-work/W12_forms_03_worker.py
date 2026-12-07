"""Lead-only worker using W12's existing Blender Python and Lumiose Toolkit."""
import copy
import json
from pathlib import Path
import sys

import W12_port as P
import W12_svpersonal as SVP
from W17_w12_02 import SOURCE as BASE


zm, pm = P.zm, P.pm
TABLES = (pm.PERSONAL, pm.CATALOG, pm.MODEL_PARAM, pm.MOVE_PARAM, pm.OYABUN)


def sv_form(row):
    fields = row['species_info']
    return fields.get('species', 0), fields.get('form', 0), fields.get('gender', 0)


def za_form(row):
    fields = row['species']
    return fields['species_index'], fields.get('species_form', 0)


def model(job, dest):
    stem, sv_dev, slot, height = job
    guest = Path(P.SV) / 'data' / stem[:6] / stem
    mod = zm.Mod(str(dest))
    host = P.pick_host(str(guest), stem, height, sv_dev)
    result = pm.port_model(P.ROOT, P.SV, mod, slot, host['folder'], sv_folder=stem, log=lambda _: None)
    folder = dest / 'romfs' / result['folder']
    required = ('.trmdl', '.trskl', '.trmmt', '_base.tracr', '_defence.hkx')
    if any(not (folder / (stem + ext)).is_file() for ext in required) or not any(folder.glob('*.tranm')):
        raise ValueError(f'Incomplete converted model or motion set for {stem}')
    if not any(folder.rglob('*.bntx')):
        raise ValueError(f'No converted textures for {stem}')
    (dest / 'model.json').write_text(json.dumps({'stem': stem, 'host': host['folder'],
        'medium_matched': host['medium_matched'], 'stand_ins': result['stand_ins']}, indent=1), encoding='utf-8')


def insert_forms(rows, key, additions):
    """Insert against the existing species/form keys while preserving the original rows' order."""
    result = list(rows)
    for row in sorted(additions, key=key):
        target = key(row)
        peers = [(i, k) for i, current in enumerate(result) if (k := key(current))[0] == target[0]]
        if not peers:
            raise ValueError(f'No Z-A base row for {target}')
        index = next((i for i, peer in peers if peer > target), peers[-1][0] + 1)
        result.insert(index, row)
    return result


def tables(census, dest):
    baseline = zm.Mod(str(BASE))
    output = zm.Mod(str(dest))
    data = {rel: pm.load(P.ROOT, baseline, rel) for rel in TABLES}
    personal, catalog, model_param, movement, alpha = [data[rel][0] for rel in TABLES]
    sv_rows = {(r['species']['species_index'], r['species'].get('species_form', 0)): r
               for r in SVP.decode_sv(work=dest, schema_output=dest)}
    sv_catalog = {sv_form(r): r for r in pm.sv_catalog(P.SV)}
    templates = {za_form(r): r for r in personal['entries']}
    alpha_at = {r.get('devNo', 0): r for r in alpha['root']}
    mapping = {int(k): v for k, v in census['remap'].items()}
    usable, _ = pm.usable_moves(P.ROOT)
    new_personal, new_catalog = [], []
    for key, entry in census['forms'].items():
        sv_dev, form = map(int, key.split('-'))
        slot, _ = entry['target']
        template = templates[(slot, 0)]
        converted = SVP.convert(sv_rows[(sv_dev, form)], template, usable, mapping)
        converted['species'].update(species_index=slot, species_form=form, f2=slot)
        for field in ('f2', 'f17'):
            if field in template:
                converted[field] = template[field]
        new_personal.append(converted)
        visual = entry['resource_key']
        for model_row in entry['models']:
            gender = model_row['gender']
            row = copy.deepcopy(sv_catalog[(*visual, gender)])
            row['species_info'] = {'species': slot, 'form': form}
            if gender:
                row['species_info']['gender'] = gender
            stem = model_row['stem']
            row['defence_path'] = f'{stem[:6]}/{stem}/{stem}_defence.hkx'
            new_catalog.append(row)
        if slot in alpha_at:
            forms = alpha_at[slot].get('formTableList') or []
            if not any(r.get('formNo', 0) == form for r in forms):
                base_move = next((r['wazaNo'] for r in forms if not r.get('formNo') and r.get('wazaNo')), None)
                if base_move is not None:
                    forms.append({'formNo': form, 'wazaNo': base_move})
                    alpha_at[slot]['formTableList'] = forms
    targets = {za_form(r) for r in new_personal}
    if len(targets) != len(new_personal) or len({sv_form(r) for r in new_catalog}) != len(new_catalog):
        raise ValueError('Duplicate CS form target')
    if any(sv_form(r)[:2] in targets for r in catalog['table']):
        raise ValueError('CS target collides with an active -02 resource row')
    personal['entries'] = insert_forms([r for r in personal['entries'] if za_form(r) not in targets],
                                       za_form, new_personal)
    catalog['table'] = insert_forms(catalog['table'], sv_form, new_catalog)
    for table, dev_key, form_key in ((model_param, 'devId', 'formId'), (movement, 'devNo', 'formNo')):
        def group_key(group):
            r = group['root'][0]
            return r.get(dev_key, 0), r.get(form_key, 0)

        rows = table['values']
        existing = {(r.get(dev_key, 0), r.get(form_key, 0)) for g in rows for r in g['root']}
        base_rows = {r.get(dev_key, 0): r for g in rows for r in g['root']
                     if not r.get(form_key) and not r.get('sex')}
        additions = [{'root': [dict(base_rows[slot], **{form_key: form})]}
                     for slot, form in sorted(targets - existing)]
        table['values'] = insert_forms(rows, group_key, additions)
    for rel, (rows, schema) in data.items():
        pm.save(output, rel, rows, schema)
    check_personal, _ = pm.load(P.ROOT, output, pm.PERSONAL)
    check_catalog, _ = pm.load(P.ROOT, output, pm.CATALOG)
    personal_at = {za_form(r): r for r in check_personal['entries'] if r.get('is_present')}
    catalog_at = {sv_form(r): r for r in check_catalog['table']}
    if any(za_form(r) not in personal_at for r in new_personal) or any(
            catalog_at.get(sv_form(r), {}).get('model_path') != r['model_path'] for r in new_catalog):
        raise ValueError('CS form rows failed round-trip')


def probe(dest, dev, form):
    from W12_spawn_probe import W9_FILES

    out = zm.Mod(str(dest))
    out.info.update(name=dest.name.removesuffix('.partial'), author='CS private Wild Zone QA')
    out.save()
    counts = {}
    for key, rel in (('encounters', pm.ENCOUNT), ('spawners', pm.SPAWNER)):
        local = Path(P.ROOT) / rel
        root = P.ROOT if local.is_file() and local.with_suffix('.bfbs').is_file() else str(W9_FILES)
        data, schema = pm.load(root, None, rel)
        rows = [r for g in data['values'] for r in g.get('root', []) if 'a0102' in (r.get('id') or '')]
        if key == 'encounters':
            for r in rows:
                r.update(devNo=dev, formNo=form, sex=-1, oyabunProbability=0.0, oyabunAdditionalLevel=0)
        else:
            rows = [r for r in rows if isinstance(r.get('coolTimeInfo'), dict)]
            for r in rows:
                r['coolTimeInfo']['time'] = 20.0
        if not rows:
            raise ValueError(f'No Wild Zone a0102 {key}')
        pm.save(out, rel, data, schema)
        decoded, _ = pm.load(root, out, rel)
        after = [r for g in decoded['values'] for r in g.get('root', []) if 'a0102' in (r.get('id') or '')]
        if key == 'encounters':
            valid = all((r.get('devNo'), r.get('formNo')) == (dev, form) for r in after)
        else:
            after = [r for r in after if isinstance(r.get('coolTimeInfo'), dict)]
            valid = all(r['coolTimeInfo']['time'] == 20.0 for r in after)
        if len(after) != len(rows) or not valid:
            raise ValueError(f'Wild Zone a0102 {key} did not round-trip')
        counts[key] = len(rows)
    (dest / 'probe-report.json').write_text(json.dumps({'dev': dev, 'form': form, **counts}), encoding='utf-8')


if __name__ == '__main__':
    command, destination, *args = sys.argv[1:]
    dest = Path(destination)
    if command == 'model':
        model(json.loads(args[0]), dest)
    elif command == 'tables':
        tables(json.loads(Path(args[0]).read_bytes()), dest)
    elif command == 'probe':
        probe(dest, *map(int, args))
    else:
        raise ValueError(command)
