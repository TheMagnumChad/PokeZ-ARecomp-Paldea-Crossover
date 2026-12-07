"""HA worker (W12's Blender Python + Lumiose Toolkit). Called by HA_build.py with CS's worker arguments.

`model` is CS's own conversion. `tables` runs CS's table code on HA's list and predecessor, then gives each
form row its base form's national number and adds the alias rows (forms Violet has no model for).
"""
import copy
import json
from pathlib import Path
import shutil
import sys

import W12_port as P
import W12_forms_03_worker as CS


zm, pm = P.zm, P.pm
HA = Path('D:/Games/Paldea/pc-agent-20261114/private/HA/dex-forms-01')


def private_host_cache():
    """The toolkit may rewrite its host cache; keep W12's copy untouched."""
    cache = HA / 'port_hosts-03.json'
    if not cache.exists() and Path(pm.HOSTS_CACHE).is_file():
        shutil.copyfile(pm.HOSTS_CACHE, cache)
    pm.HOSTS_CACHE = str(cache)


def tables(plan, dest):
    CS.BASE = Path(plan['predecessor']['path'])
    CS.tables(plan, dest)
    output = zm.Mod(str(dest))
    data = {rel: pm.load(P.ROOT, output, rel) for rel in CS.TABLES}
    personal, catalog, model_param, movement, alpha = [data[rel][0] for rel in CS.TABLES]
    by_key = {CS.za_form(r): r for r in personal['entries']}
    for entry in plan['forms'].values():
        slot, form = entry['target']
        by_key[(slot, form)]['species']['f2'] = by_key[(slot, 0)]['species']['f2']

    new_catalog, targets = [], set()
    for item in plan['aliases'].values():
        slot, form = key = tuple(item['target'])
        alias = item['alias_form']
        targets.add(key)
        sources = [r for r in catalog['table'] if CS.sv_form(r)[:2] == (slot, alias)]
        if not sources or any(CS.sv_form(r)[:2] == key for r in catalog['table']):
            raise ValueError(f'{key}: cannot alias form {alias}')
        for source in sources:
            row = copy.deepcopy(source)
            row['species_info'] = dict(row['species_info'], species=slot, form=form)
            new_catalog.append(row)
        # The personal row stays the predecessor's own (Violet has none to convert).
        if not by_key.get(key, {}).get('is_present'):
            raise ValueError(f'{key}: no present personal row')
    catalog['table'] = CS.insert_forms(catalog['table'], CS.sv_form, new_catalog)
    for table, dev_key, form_key in ((model_param, 'devId', 'formId'), (movement, 'devNo', 'formNo')):
        def group_key(group):
            r = group['root'][0]
            return r.get(dev_key, 0), r.get(form_key, 0)

        rows = table['values']
        existing = {(r.get(dev_key, 0), r.get(form_key, 0)): r for g in rows for r in g['root'] if not r.get('sex')}
        additions = [{'root': [dict(existing[(slot, 0)], **{form_key: form})]}
                     for slot, form in sorted(targets - existing.keys())]
        table['values'] = CS.insert_forms(rows, group_key, additions)
    for rel, (rows, schema) in data.items():
        pm.save(output, rel, rows, schema)

    check_catalog, _ = pm.load(P.ROOT, output, pm.CATALOG)
    check_personal, _ = pm.load(P.ROOT, output, pm.PERSONAL)
    have = {CS.sv_form(r)[:2] for r in check_catalog['table']}
    present = {CS.za_form(r) for r in check_personal['entries'] if r.get('is_present')}
    wanted = targets | {tuple(e['target']) for e in plan['forms'].values()}
    if wanted - have or wanted - present:
        raise ValueError(f'HA rows failed read-back: {sorted(wanted - (have & present))}')


if __name__ == '__main__':
    command, destination, *args = sys.argv[1:]
    dest = Path(destination)
    if command == 'model':
        private_host_cache()
        CS.model(json.loads(args[0]), dest)
    elif command == 'tables':
        tables(json.loads(Path(args[0]).read_bytes()), dest)
    else:
        raise ValueError(command)
