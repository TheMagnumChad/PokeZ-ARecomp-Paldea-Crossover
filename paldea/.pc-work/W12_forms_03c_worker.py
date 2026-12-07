"""Blender-only worker for W12 -03c. All writes go to private staging."""
import copy
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp

from W12_build_03c import HERE, STOCK, TABLES, digest
from W12_forms_03_worker import P, SVP, insert_forms, model, pm, sv_form, za_form, zm
from W12_03c_check import verify

TERA = Path('D:/Games/Paldea/Tera/Tera-Setup/python/python.exe')


def data_at(plan):
    data = {}
    for rel, record in plan['tables'].items():
        path = Path(record['path'])
        if digest(path) != record['sha256']:
            raise ValueError(f'Pinned table changed: {path}')
        data[rel] = pm.load(str(path.parents[len(Path(rel).parts) - 1]), None, rel,
                            zm.schema_for(str(STOCK / rel)))
    return data


def model_job(plan, target, stem):
    job, = [j for j in plan['jobs'] if j[0] == stem]
    target.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(mkdtemp(prefix=stem + '-', dir=target.parent))
    # Keep any toolkit host cache writes out of the existing W12 staging.
    cache = target.parent.parent / 'port-hosts.json'
    if not cache.exists() and Path(pm.HOSTS_CACHE).is_file():
        shutil.copyfile(pm.HOSTS_CACHE, cache)
    pm.HOSTS_CACHE = str(cache)
    model(job, stage)
    subprocess.run([str(TERA), '-c',
                    'import sys,json; from pathlib import Path; sys.path.insert(0,sys.argv[1]); '
                    'from FP_w12 import recover; r=Path(sys.argv[2]); '
                    'm=json.loads(Path(sys.argv[3]).read_bytes()); '
                    'recover(r,r,{v["relative_file"][6:] for v in m["files"] if v["relative_file"].startswith("romfs/")})',
                    str(HERE), str(stage / 'romfs'), str(Path(plan['base']) / 'overlay-manifest.json')],
                   check=True, timeout=160)
    (stage / 'complete.json').write_text(json.dumps(job), encoding='utf-8')
    stage.rename(target)


def tables(plan, output, work):
    data = data_at(plan)
    personal, catalogue, param, movement, alpha = [data[rel][0] for rel in TABLES]
    before = copy.deepcopy([personal, catalogue, param, movement, alpha])
    donor = {sv_form(row): row for row in pm.sv_catalog(P.SV)}
    by_key = {za_form(row): row for row in personal['entries']}
    present = {key[0] for key, row in by_key.items() if row.get('is_present')}
    personal_new = []
    catalogue_new = []
    for item in plan['forms']:
        slot, form = key = tuple(item['target'])
        source = tuple(item['sv'])
        if key not in by_key:
            if not personal_new:
                sv_rows = {za_form(row): row for row in SVP.decode_sv(work=work, schema_output=work)}
                remap = json.loads((P.BASE / 'species-remap-01.json').read_bytes())['map']
                usable, _ = pm.usable_moves(P.ROOT)
            template = by_key[slot, 0]
            row = SVP.convert(sv_rows[source], template, usable, {int(k): v for k, v in remap.items()})
            row['species'].update(species_index=slot, species_form=form, f2=template['species']['f2'])
            row['evo_table'] = [e for e in row['evo_table'] if e.get('species') in present]
            for field in ('f2', 'f17'):
                if field in template:
                    row[field] = template[field]
            personal_new.append(row)
        elif not by_key[key].get('is_present'):
            raise ValueError(f'{key}: cannot replace an existing inactive personal row')

        existing = {int(gender) for gender in item['existing']}
        if item['alias']:
            for original in catalogue['table']:
                dev, base_form, gender = sv_form(original)
                if (dev, base_form) == (slot, 0) and gender not in existing:
                    visual = copy.deepcopy(original)
                    visual['species_info']['form'] = form
                    catalogue_new.append(visual)
        for gender, stem in item['models']:
            if gender in existing:
                continue
            visual = copy.deepcopy(donor[(*source, gender)])
            if Path(visual['model_path']).stem != stem:
                raise ValueError(f'Donor catalogue changed for {source}/{gender}')
            visual['species_info'].update(species=slot, form=form)
            visual['defence_path'] = f'{stem[:6]}/{stem}/{stem}_defence.hkx'
            catalogue_new.append(visual)
    personal['entries'] = insert_forms(personal['entries'], za_form, personal_new)
    catalogue['table'] = insert_forms(catalogue['table'], sv_form, catalogue_new)

    targets = {tuple(item['target']) for item in plan['forms']}
    for table, dev_key, form_key in ((param, 'devId', 'formId'), (movement, 'devNo', 'formNo')):
        def key(row):
            return row.get(dev_key, 0), row.get(form_key, 0)

        existing = {key(row): row for group in table['values'] for row in group['root'] if not row.get('sex')}
        added = [{'root': [dict(existing[slot, 0], **{form_key: form})]}
                 for slot, form in sorted(targets - existing.keys())]
        table['values'] = insert_forms(table['values'], lambda group: key(group['root'][0]), added)
    for row in alpha['root']:
        forms = row.get('formTableList') or []
        donor_alpha = next((r for r in forms if not r.get('formNo') and r.get('wazaNo')), None)
        if donor_alpha:
            existing = {r.get('formNo', 0) for r in forms}
            for slot, form in sorted(targets):
                if slot == row.get('devNo', 0) and form not in existing:
                    forms.append(dict(donor_alpha, formNo=form))
    mod = zm.Mod(str(output))
    for rel, (doc, schema) in data.items():
        pm.save(mod, rel, doc, schema)
    after = [pm.load(P.ROOT, mod, rel, data[rel][1])[0] for rel in TABLES]
    verify(plan, before, after, output)


def seal(plan, work, destination, token):
    base = Path(plan['base'])
    manifest_path = base / 'overlay-manifest.json'
    if digest(manifest_path) != plan['base_manifest_sha256']:
        raise ValueError('Shared W12 manifest changed')
    manifest = json.loads(manifest_path.read_bytes())
    output = Path(mkdtemp(prefix='seal-', dir=work))
    original = {r['relative_file']: r for r in manifest['files']}
    files = {}
    replaced = {'romfs/' + rel for rel in TABLES} | {'mod.json'}
    for rel, record in original.items():
        path = base / rel
        if path.stat().st_size != record['size']:
            raise ValueError(f'Sealed base size mismatch: {path}')
        if rel not in replaced:
            files[rel] = path
    for job in plan['jobs']:
        folder = work / 'models' / job[0]
        if json.loads((folder / 'complete.json').read_bytes()) != job:
            raise ValueError(f'Wrong model checkpoint: {folder}')
        for path in (folder / 'romfs').rglob('*'):
            if not path.is_file():
                continue
            rel = path.relative_to(folder).as_posix()
            collision = files.get(rel, STOCK / rel.removeprefix('romfs/'))
            if collision.is_file():
                if digest(path) != digest(collision):
                    raise ValueError(f'Model collision: {rel}')
                continue
            files[rel] = path
    for rel, source in files.items():
        target = output / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(source, target)
    tables(plan, output, work)
    meta = json.loads((base / 'mod.json').read_bytes())
    meta['name'] = plan['name']
    (output / 'mod.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    records = [original[rel] if rel in original and rel not in replaced else
               {'relative_file': rel, 'size': (output / rel).stat().st_size, 'sha256': digest(output / rel)}
               for rel in sorted(set(files) | replaced)]
    (output / 'overlay-manifest.json').write_text(json.dumps(
        {'mod': plan['name'], 'base_manifest_sha256': plan['base_manifest_sha256'],
         'plan_sha256': token, 'files': records}, indent=2), encoding='utf-8')
    (output / 'build-plan.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
    output.rename(destination)
    print(f'Sealed {destination}')


if __name__ == '__main__':
    action, path, *args = sys.argv[1:]
    plan = json.loads(Path(path).read_bytes())
    if action == 'model':
        model_job(plan, Path(args[0]), args[1])
    elif action == 'seal':
        seal(plan, Path(args[0]), Path(args[1]), args[2])
    else:
        raise ValueError(action)

