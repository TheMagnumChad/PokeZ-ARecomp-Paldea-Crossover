"""Lead-only W12 conversion of the sealed CU inputs into a separate forms delta."""
import copy
import json
from pathlib import Path
import re
import sys
import tempfile
from tempfile import TemporaryDirectory

import CU_starmobile as CU
from W12_mount import MODS
from W9T_tera_save import TYPES


def insert_forms(rows, key, additions):
    targets = {key(row) for row in additions}
    keys = [key(row) for row in rows]
    anchor, = (i for i, entry in enumerate(keys) if entry == (CU.DEV, 0))
    return ([row for row, k in zip(rows[:anchor + 1], keys[:anchor + 1], strict=True) if k not in targets]
            + sorted(additions, key=key)
            + [row for row, k in zip(rows[anchor + 1:], keys[anchor + 1:], strict=True) if k not in targets])


def tables(P, baseline, output, inputs):
    pm = P.pm
    personal, personal_schema = pm.load(P.ROOT, baseline, pm.PERSONAL)
    catalog, catalog_schema = pm.load(P.ROOT, baseline, pm.CATALOG)

    def personal_key(row):
        return row['species']['species_index'], row['species'].get('species_form', 0)

    def catalog_key(row):
        return row['species_info']['species'], row['species_info'].get('form', 0)

    base, = (row for row in personal['entries'] if personal_key(row) == (CU.DEV, 0))
    if not base.get('is_present'):
        raise ValueError('CU baseline does not enable Revavroom')
    if any(catalog_key(row) in {(CU.DEV, i) for i in range(1, 6)} for row in catalog['table']):
        raise ValueError('CU baseline already binds a Starmobile model')
    base_catalog, = (row for row in catalog['table'] if catalog_key(row) == (CU.DEV, 0))
    person_rows, model_rows = [], []
    for form in range(1, 6):
        path = f'{CU.folder(form)}/{CU.stem(form)}'
        row = copy.deepcopy(base)
        row['species']['species_form'] = form
        row['f3'], row['f4'] = (TYPES.index(t) for t in inputs['types'][str(form)])
        person_rows.append(row)
        model_rows.append({'species_info': {'species': CU.DEV, 'form': form},
                           'model_path': path + '.trmdl', 'material_table_path': path + '.trmmt',
                           'config_path': path + '.trpokecfg', 'defence_path': path + '_defence.hkx',
                           'animations': [{'path': path + '_base.tracn'}],
                           'skeletons': [{'path': path + '.trskl'}],
                           'icon_path': base_catalog['icon_path']})
    personal['entries'] = insert_forms(personal['entries'], personal_key, person_rows)
    catalog['table'] = insert_forms(catalog['table'], catalog_key, model_rows)
    pm.save(output, pm.PERSONAL, personal, personal_schema)
    pm.save(output, pm.CATALOG, catalog, catalog_schema)
    readback, _ = pm.load(P.ROOT, output, pm.CATALOG)
    actual = {catalog_key(r): r for r in readback['table']}
    for row in model_rows:
        registered = actual[catalog_key(row)]
        if registered['model_path'] != row['model_path']:
            raise ValueError(f"CU catalog failed readback: {row['model_path']}")
        refs = [registered[key] for key in ('model_path', 'material_table_path', 'config_path', 'defence_path')]
        refs += [item['path'] for key in ('animations', 'skeletons') for item in registered[key]]
        if not all(Path(output.path_for('ik_pokemon/data/' + ref)).is_file() for ref in refs):
            raise ValueError(f"CU catalog contains an unresolved path: {row['model_path']}")

    for relative, dev_key, form_key in ((pm.MODEL_PARAM, 'devId', 'formId'),
                                        (pm.MOVE_PARAM, 'devNo', 'formNo')):
        data, schema = pm.load(P.ROOT, baseline, relative)

        def key(group):
            row, = group['root']
            return row.get(dev_key, 0), row.get(form_key, 0)

        base_group, = (group for group in data['values'] if key(group) == (CU.DEV, 0))
        additions = [{'root': [dict(base_group['root'][0], **{form_key: form})]} for form in range(1, 6)]
        data['values'] = insert_forms(data['values'], key, additions)
        pm.save(output, relative, data, schema)

    # Reserve the boss's own form keys so wild_single lookups can resolve in the Rogue arena.
    wild, schema = pm.load(P.ROOT, baseline, pm.WILD_CAT)
    source = CU.checked(CU.W12_INPUT, inputs['wild'])
    for form in range(1, 6):
        name = f'{CU.DEV:04d}_{form:02d}_00'
        if name in wild['names']:
            raise ValueError(f'CU wild_single key already exists: {name}')
        output.add_bytes(f'{pm.WILD_DIR}/{name}.bin', source)
        wild['names'].append(name)
    wild['names'].sort()
    pm.save(output, pm.WILD_CAT, wild, schema)


def build(baseline_name, moves):
    import W12_port as P

    if not re.fullmatch(r'w12-sv-pokemon-03(?:-[a-z0-9-]+)?', baseline_name):
        raise ValueError('CU requires a sealed W12 -03 baseline name')
    if CU.PORT.exists():
        raise FileExistsError(CU.PORT)
    baseline_path = MODS / baseline_name
    baseline_raw = (baseline_path / 'overlay-manifest.json').read_bytes()
    baseline_manifest = json.loads(baseline_raw)
    if baseline_manifest.get('sv_identity') != CU.SOURCE.identity():
        raise ValueError('CU W12 baseline built from a different SV source')
    pm = P.pm
    baseline_rows = {row['relative_file']: row for row in baseline_manifest['files']}
    for table in (pm.PERSONAL, pm.CATALOG, pm.MODEL_PARAM, pm.MOVE_PARAM, pm.WILD_CAT):
        row = baseline_rows.get('romfs/' + table)
        if row:
            CU.checked(baseline_path, row)
        elif table != pm.WILD_CAT or (baseline_path / 'romfs' / table).exists():
            raise ValueError(f'CU W12 baseline table is unsealed: {table}')
    _, moves_sha, _ = CU.move_manifest(moves)
    prepared, prepared_sha = CU.input_manifest()
    w12_inputs_raw = (CU.W12_INPUT / 'manifest.json').read_bytes()
    w12_inputs = json.loads(w12_inputs_raw)
    if w12_inputs['cu_input_sha256'] != prepared_sha:
        raise ValueError('CU W12 input seal disagrees with the vehicle extraction')
    for form in prepared['forms']:
        for row in form['files']:
            CU.checked(CU.PREPARED, row)
    baseline = P.zm.Mod(str(baseline_path))
    receipts = []
    with TemporaryDirectory(dir=CU.WORK, prefix='cv') as temp:
        out_path = Path(temp) / 'out'
        output = P.zm.Mod(str(out_path))
        for item in prepared['forms']:
            form = item['form']
            name = CU.stem(form)
            port = P.pm.port_model(P.ROOT, str(CU.PREPARED / 'pokemon'), output, CU.DEV,
                                    CU.HOST, sv_folder=name, log=lambda _: None)
            root = out_path / 'romfs' / port['folder']
            source = CU.PREPARED / 'pokemon/data' / CU.folder(form)
            if (root / (name + '.trpokecfg')).read_bytes() != CU.checked(CU.PREPARED, item['cfg']):
                raise ValueError(f'CU W12 plain cfg mismatch: form {form}')
            for slot in prepared['slots']:
                clip = f'{name}_{slot}.tranm'
                body = (root / clip).read_bytes()
                if 'turn' not in slot and body != (source / clip).read_bytes():
                    raise ValueError(f'CU did not preserve its own vehicle motion: {clip}')
            for extension in ('.trmdl', '.trmsh', '.trskl', '.trmtr', '.trmmt', '_base.tracr', '_defence.hkx'):
                if not (root / (name + extension)).is_file():
                    raise ValueError(f'Incomplete CU port: {name}{extension}')
            if any((baseline_path / path.relative_to(out_path)).exists() for path in root.rglob('*') if path.is_file()):
                raise ValueError(f'CU would replace a sealed W12 model file: {name}')
            receipts.append({'form': form, 'model': port['folder'], 'palette': item['palette'],
                             'stand_ins': port['stand_ins'], 'ragdoll': port.get('ragdoll')})
        tables(P, baseline, output, w12_inputs)
        files = [{'relative_file': path.relative_to(out_path).as_posix(), 'size': path.stat().st_size,
                  'sha256': CU.digest(path.read_bytes())} for path in sorted((out_path / 'romfs').rglob('*'))
                 if path.is_file()]
        manifest = {'baseline': baseline_name, 'baseline_sha256': CU.digest(baseline_raw),
                    'sv_identity': CU.SOURCE.identity(), 'cu_input_sha256': prepared_sha,
                    'moves_sha256': moves_sha, 'w12_input_sha256': CU.digest(w12_inputs_raw),
                    'forms': receipts, 'files': files}
        CU.record(out_path, 'overlay-manifest.json', json.dumps(manifest, indent=1).encode())
        out_path.rename(CU.PORT)
    print(f'CU W12 delta sealed: {len(receipts)} forms, {len(files)} files')


if __name__ == '__main__':
    from argparse import ArgumentParser

    parser = ArgumentParser(description=__doc__)
    parser.add_argument('baseline', help='Sealed W12 -03 mod name')
    parser.add_argument('--moves', type=Path, default=CU.MOVES)
    options = parser.parse_args(sys.argv[1:])
    tempfile.tempdir = str(CU.WORK)
    build(options.baseline, options.moves)
