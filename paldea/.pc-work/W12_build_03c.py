"""Freeze and run the W12 -03c form jobs. --dry uses only the standard Python path."""
import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

from W12_env import PYTHON
from W16_flatwalk import Walk

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
SHARED = PRIVATE.parent.parent / 'shared-build'
STOCK = PRIVATE / 'w12/za-root'
TSV = PRIVATE.parent.parent / 'temp/xk/w12-missing-forms-sources.tsv'
HERE = Path(__file__).resolve().parent
TABLES = (
    'avalon/data/personal_array.bin',
    'ik_pokemon/catalog/catalog/poke_resource_table.trpmcatalog',
    'param_chr/data/pokemon/poke_model_param/poke_model_param_array.bin',
    'param_chr/data/character/pokemon/poke_movement_param/poke_movement_param_array.bin',
    'world/ik_data/field/oyabun/oyabun_waza/oyabun_waza.bin',
)
NAME = 'w12-sv-pokemon-03-c'


def digest(path):
    with path.open('rb') as file:
        from hashlib import file_digest
        return file_digest(file, 'sha256').hexdigest()


def make_plan():
    pin = SHARED / 'current.json'
    receipts = sorted((PRIVATE / 'runs').glob('*/vp-shared.json'),
                      key=lambda p: p.stat().st_mtime, reverse=True)
    for receipt in receipts:
        data = json.loads(receipt.read_bytes())
        mounted = data.get('pin', data).get('mods', {})
        if 'w12-sv-pokemon' in mounted and 'w12-sv-pokemon' not in data.get('mods_off', ()):
            pin = receipt
            break
    selected = json.loads(pin.read_bytes())
    base = Path(selected.get('pin', selected)['mods']['w12-sv-pokemon']).resolve()
    if not base.is_relative_to((SHARED / 'store').resolve()) or not (base / 'overlay-manifest.json').is_file():
        raise ValueError(f'Expected sealed shared W12 store entry: {base}')
    scratch = os.environ.get('W12_MOD')
    name = NAME
    table_root = base
    if scratch:
        if Path(scratch).name != scratch or 'scratch' not in scratch.lower():
            raise ValueError('W12_MOD must be a private scratch mod name containing scratch')
        table_root = PRIVATE / 'w12/mods' / scratch
        name = scratch + '-03-c'
    tables = {}
    for rel in TABLES:
        sealed = base / 'romfs' / rel
        original = sealed if sealed.is_file() else STOCK / rel
        source = table_root / 'romfs' / rel if scratch else original
        if scratch and (source.samefile(original) or digest(source) != digest(original)):
            raise ValueError(f'Scratch table needs a separate byte copy: {source}')
        tables[rel] = {'path': str(source), 'sha256': digest(source)}
    catalog = {}
    for row in Walk(Path(tables[TABLES[1]]['path']).read_bytes()).root()['f1']:
        key = row['f0']
        if row.get('f1'):
            catalog.setdefault((key.get('f0', 0), key.get('f1', 0)), {})[key.get('f2', 0)] = row['f1']
    forms = []
    jobs = {}
    with TSV.open(newline='', encoding='utf-8') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            dev, form, slot = (int(row[k]) for k in ('w12_species', 'w12_form', 'w12_target_slot'))
            key = slot, form
            genders = list(map(int, row['catalogue_gender'].split(';')))
            source_jobs = json.loads(row['w12_job_json'])
            if not source_jobs and (dev, form) != (744, 1):
                raise ValueError(f'Unexpected alias: {row}')
            if not source_jobs and not catalog.get((slot, 0)):
                raise ValueError(f'Missing form-0 alias donor: {key}')
            forms.append({'sv': [dev, form], 'target': list(key), 'alias': not source_jobs,
                          'models': [[gender, item[0]] for gender, item in zip(genders, source_jobs)]
                          if source_jobs else [], 'existing': catalog.get(key, {})})
            for gender, job in zip(genders, source_jobs, strict=bool(source_jobs)):
                stem, src, dst, height = job
                if (src, dst) != (dev, slot):
                    raise ValueError(f'Inconsistent W12 job: {job}')
                if gender not in catalog.get(key, {}):
                    rel = Path('ik_pokemon/data') / stem[:6] / stem / (stem + '.trmdl')
                    if not any((root / rel).is_file() for root in (base / 'romfs', STOCK)):
                        jobs.setdefault(stem, job)
    if len(forms) != 36 or len({tuple(f['target']) for f in forms}) != 36:
        raise ValueError('Expected 36 distinct target keys')
    return {'name': name, 'pin': str(pin), 'base': str(base), 'tables': tables, 'forms': forms,
            'base_manifest_sha256': digest(base / 'overlay-manifest.json'), 'jobs': list(jobs.values())}


def call(command, *args, timeout):
    subprocess.run([str(PYTHON), '-B', str(HERE / 'W12_forms_03c_worker.py'), command, *map(str, args)],
                   check=True, timeout=timeout)


def build(plan):
    data = json.dumps(plan, indent=2, sort_keys=True) + '\n'
    token = sha256(data.encode()).hexdigest()
    work = PRIVATE / 'w12' / ('work-' + plan['name'])
    dest = PRIVATE / 'w12/mods' / plan['name']
    if dest.exists():
        raise ValueError(f'Sealed destination already exists: {dest}')
    work.mkdir(parents=True, exist_ok=True)
    frozen = work / 'plan.json'
    if frozen.exists() and frozen.read_text(encoding='utf-8') != data:
        raise ValueError(f'Frozen inputs changed: {frozen}')
    frozen.write_text(data, encoding='utf-8')
    start = monotonic()
    end = start + 2100
    for job in plan['jobs']:
        folder = work / 'models' / job[0]
        if (folder / 'complete.json').is_file():
            continue
        if monotonic() > end:
            print(f'Resume with the same command. Checkpoints: {work}')
            return
        call('model', frozen, folder, job[0], timeout=240)
    if monotonic() > end:
        print(f'Resume with the same command to seal: {work}')
        return
    call('seal', frozen, work, dest, token, timeout=int(start + 2350 - monotonic()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry', action='store_true')
    args = parser.parse_args()
    plan = make_plan()
    if args.dry:
        print(json.dumps(plan, indent=2, sort_keys=True))
    else:
        build(plan)


if __name__ == '__main__':
    main()

