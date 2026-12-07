"""Build and validate the EZ alternate-form supplement from sealed local inputs."""
import argparse
import shutil
from tempfile import TemporaryDirectory
from unittest.mock import patch
import DI_form_slots as di
import hashlib
import json
from pathlib import Path

import EW_fix8 as ew
import W16_behavior as w


def tables():
    roots = [*ew.PRIVATE.glob('w6t*-tf7'), ew.PRIVATE/'w25', ew.PRIVATE/'chatgpt']
    for root in roots:
        for path in root.rglob('trdata_array.bin'):
            name = path.relative_to(ew.PRIVATE).as_posix()
            if 'tf7' in name or name.startswith('chatgpt/ET/r1/'):
                yield path


def inventory():
    with patch.object(w, "OVERLAY", di.V6):
        ew.sources.cache_clear()
        schema, stock, overlay, _ = ew.sources()
        ew.sources.cache_clear()
    seen, trainers = set(), set()
    for path in tables():
        body = path.read_bytes()
        digest = hashlib.sha256(body).digest()
        if digest in seen:
            continue
        seen.add(digest)
        for row in schema.decode(body, enum_names=False)['values']:
            for i in range(1, 7):
                poke = row[f'poke{i}']
                if poke['devId']:
                    trainers.add((poke['devId'], poke['formId']))
    w12 = ew.PRIVATE/'w12'
    def load(name):
        return json.loads((w12/name).read_bytes())
    added = {(int(v), 0) for v in load('species-remap-01.json')['map'].values()}
    forms = load('species-remap-forms-w12-sv-pokemon-02.json')['forms']
    custom = load('species-custom-01.json')
    added.update((int(v), 0) for v in custom['species'])
    for key in [*(v['slot_form'] for v in forms.values()), *custom['forms']]:
        added.add(tuple(map(int, key.split('-'))))
    v6 = json.loads(di.verified(di.V6/'overlay-manifest.json', di.V6_SHA))
    added.update(tuple(map(int, v.split('-'))) for v in v6['forms']['slots'].values())
    paradox = {'Great Tusk', 'Scream Tail', 'Brute Bonnet', 'Flutter Mane', 'Slither Wing',
               'Sandy Shocks', 'Iron Treads', 'Iron Bundle', 'Iron Hands', 'Iron Jugulis',
               'Iron Moth', 'Iron Thorns', 'Roaring Moon', 'Iron Valiant', 'Walking Wake',
               'Iron Leaves', 'Koraidon', 'Miraidon'}
    species = load('species-keys-01.json')['species']
    added.update((int(k), 0) for k, v in species.items() if v['name'] in paradox)
    needed = trainers | added
    missing = sorted((d, f) for d, f in needed if f'{d:04}_{f:02}_00' not in stock | overlay)
    print(f'{len(seen)} distinct tables, {len(trainers)} trainer pairs, {len(needed)} total, {len(missing)} missing: {missing[:10]}')
    return needed, missing



REV = ew.PRIVATE/'w16/EZ-v6-01'


def manifest(directory):
    return json.loads((directory/'overlay-manifest.json').read_bytes())


def stage(missing):
    info = manifest(di.V6)
    table_file = 'W16-behavior-table.json'
    data = json.loads(di.verified(di.V6/table_file, di.TABLE_SHA))
    table = data['table']
    schema, native = w.za_records()
    anime_schema, animation = w.za_anime()
    with TemporaryDirectory(dir=REV.parent) as scratch:
        out = Path(scratch)/'overlay'
        shutil.copytree(di.V6, out)
        rows = {r['logical_path']: r for r in info['files']}
        def put(logical, body):
            rel = f'mods/{w.MOD}/romfs/{logical}'
            path = out/rel
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(body)
            rows[logical] = dict(logical_path=logical, relative_file=rel, size=len(body),
                                 sha256=hashlib.sha256(body).hexdigest())
        for directory, catalog, field, encoder, decoder, count, total in (
            (w.LOGICAL_DIR, w.LOGICAL_CATALOGUE, 'record', w.wild_single_db, schema,
             'generated_records', 'catalogue_stems'),
            (w.LOGICAL_ANIME_DIR, w.LOGICAL_ANIME_CATALOGUE, 'anime', w.chara_anime_db,
             anime_schema, 'generated_anime_records', 'anime_catalogue_stems')):
            stems = set(w.Walk((out/rows[catalog]['relative_file']).read_bytes()).root()['f0'])
            for dev, form in missing:
                stem = f'{dev:04}_{form:02}_00'
                if stem in stems:
                    continue
                base = f'{dev}-0'
                entry = table.get(base)
                record = entry[field] if entry else (native[base]['record'] if field=='record' else animation[base])
                body = encoder(record)
                if decoder.decode(body)['root'] != [record]:
                    raise ValueError(f'Round-trip failed for {stem}')
                put(directory+stem+'.bin', body)
                stems.add(stem)
                info[count] += 1
                target = table.setdefault(f'{dev}-{form}', dict(dev=dev, form=form))
                target[field] = record
                target['ez_'+field+'_base'] = ('w16:' if entry else 'stock-za:') + base
            put(catalog, w.catalogue(sorted(stems)))
            info[total] = len(stems)
        info['files'] = list(rows.values())
        info['catalogue_added_stems'] = info['catalogue_stems'] - info['stock_catalogue_stems']
        info['ez_base_manifest'] = di.V6_SHA
        (out/table_file).write_text(json.dumps(data), encoding='utf-8')
        (out/'overlay-manifest.json').write_text(json.dumps(info, indent=1), encoding='utf-8')
        check(out, missing)
        out.rename(REV)


def check(directory, needed):
    current = manifest(directory)
    if current['ez_base_manifest'] != di.V6_SHA:
        raise ValueError('Unexpected EZ base')
    rows = {r['logical_path']:r for r in current['files']}
    baseline = json.loads(di.verified(di.V6/'overlay-manifest.json', di.V6_SHA))
    for row in baseline['files']:
        key = row['logical_path']
        if key not in (w.LOGICAL_CATALOGUE, w.LOGICAL_ANIME_CATALOGUE) and rows[key] != row:
            raise ValueError(f'Original record changed: {key}')
    for row in rows.values():
        di.verified(directory/row['relative_file'], row['sha256'])
    for cat, prefix, stock in [(w.LOGICAL_CATALOGUE,w.LOGICAL_DIR,w.ZA_CATALOGUE),
                               (w.LOGICAL_ANIME_CATALOGUE,w.LOGICAL_ANIME_DIR,w.ANIME_CATALOGUE)]:
        actual = w.Walk((directory/rows[cat]['relative_file']).read_bytes()).root()['f0']
        expected = set(w.Walk(stock.read_bytes()).root()['f0'])
        expected.update(p[len(prefix):-4] for p in rows if p.startswith(prefix))
        if actual != sorted(expected):
            raise ValueError(f'Catalogue mismatch: {cat}')
        absent = [(d,f) for d,f in needed if f'{d:04}_{f:02}_00' not in expected]
        if absent:
            raise ValueError(f'{len(absent)} unresolved: {sorted(absent)[:10]}')


def mount(data):
    """Extend the form-slot mount in private QA, or install the revision in fresh QA."""
    mod = data/'mods'/w.MOD
    current = manifest(REV)
    if not data.is_dir():
        raise ValueError('Missing private QA data directory')
    if not mod.exists():
        shutil.copytree(REV/'mods'/w.MOD, mod)
        return
    old = {r['relative_file']:r for r in manifest(di.V6)['files']}
    for rel, row in old.items():
        di.verified(data/rel, row['sha256'])
    for row in current['files']:
        rel = row['relative_file']
        if rel in old and old[rel]['sha256'] == row['sha256']:
            continue
        target = data/rel
        if rel not in old and target.exists():
            raise ValueError(f'Unexpected form record: {rel}')
        # Replace a directory entry without writing through a possible hard link.
        with TemporaryDirectory(dir=target.parent) as scratch:
            copied = Path(scratch)/'new.bin'
            shutil.copyfile(REV/rel, copied)
            copied.replace(target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    needed, missing = inventory()
    if not args.check and not REV.exists():
        stage(missing)
    check(REV, needed)
    print(f'EZ revision: {len(needed)} resolved, 0 missing')

