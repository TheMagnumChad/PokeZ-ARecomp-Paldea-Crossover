"""Add missing W12/W18 behavior keys to the retained W16 v6 overlay."""
import json

import W16_compass_learn as C
import W16_mount
from CS_census import BASE, CATALOG, WORK, ZA_ROOT, resource_keys
from W12_build_03b import make_plan
from W16_spawn_cover import anime_for

W = C.W
PRIVATE = C.PRIVATE
BASELINE = PRIVATE / 'w16/overlay-v6'
OUTPUT = PRIVATE / 'w16/overlay-v7-mn'


def read(path):
    return json.loads(path.read_bytes())


def inventory():
    relative = CATALOG['za']
    stock = resource_keys((ZA_ROOT / relative).read_bytes())
    ported = resource_keys((BASE / 'romfs' / relative).read_bytes())
    targets = {C.key_of(*key): C.key_of(*key) for key in ported.keys() - stock.keys()}
    for key, row in read(WORK / 'census.json')['forms'].items():
        targets[C.key_of(*row['target'])] = key
    plan = make_plan(dry=True)
    for name in ('regenerate', 'add'):
        for row in plan[name]:
            targets[C.key_of(*row['target'])] = C.key_of(*row['sv'])
    ha = read(PRIVATE / 'HA/dex-forms-01/census.json')
    for key, row in ha['forms'].items():
        targets[C.key_of(*row['target'])] = key
    custom = read(PRIVATE / 'w12/species-custom-01.json')
    donors = {f'{dev}-0': row['behavior_from'] for dev, row in custom['species'].items()}
    donors.update({key: row['behavior_from'] for key, row in custom['forms'].items()})
    targets.update({key: key for key in donors})
    remap = read(PRIVATE / 'w12/species-remap-01.json')['map']
    inverse = {str(slot): dev for dev, slot in remap.items()}
    for key, original in targets.items():
        if key == original:
            dev, form = original.split('-')
            targets[key] = f'{inverse.get(dev, dev)}-{form}'
    return targets, donors


def main():
    W.self_test()
    manifest_path = BASELINE / 'overlay-manifest.json'
    table_path = BASELINE / 'W16-behavior-table.json'
    manifest, receipt = read(manifest_path), read(table_path)
    old = receipt['table']
    targets, donors = inventory()
    missing = sorted(targets.keys() - old.keys(), key=C.sort_key)
    print('Missing v6 keys:', ', '.join(missing))
    schema, stock = W.za_records()
    names = W.action_names()
    sv = W.sv_records(names)
    model = W.Model([(key, sv[key]['features'], row['temperament'], row['record'])
                     for key, row in stock.items() if key in sv and row['temperament']])
    _, stock_anime = W.za_anime()
    paths = {row['logical_path'] for row in manifest['files']}
    assert len(paths) == len(manifest['files'])
    additions, anime = {}, {}
    for key in missing:
        dev, form = C.sort_key(key)
        assert W.LOGICAL_DIR + C.stem_of(key) + '.bin' not in paths, key
        original = targets[key]
        donor = donors.get(key, original.split('-')[0] + '-0')
        if key in stock:
            native = stock[key]
            if not native['temperament']:
                raise ValueError(f'{key}: untagged stock behavior')
            entry = dict(native, source='za_native', analog=key, confidence=1.0, locomotion=None)
        elif original in sv and key not in donors:
            features = sv[original]['features']
            force = 'Cowardice' if W.sv_escapes(features) else None
            tm, confidence, record, analog, near = model.assign(features, force=force)
            entry = dict(source='learned', temperament=tm, record=record, analog=analog,
                         confidence=round(confidence, 3), nearest=near, locomotion=W.locomotion(features),
                         sv_features=features, sv_sha256=sv[original]['sha256'])
        else:
            entry = dict(old[donor], source='custom' if key in donors else 'sv_form',
                         sv_features=None, sv_sha256=None, behavior_from=donor)
        entry.update(dev=dev, form=form, sv_key=original)
        rec, entry['anime_source'] = anime_for(entry, stock_anime)
        if rec is not None:
            assert W.LOGICAL_ANIME_DIR + C.stem_of(key) + '.bin' not in paths, key
            entry['anime'] = anime[key] = rec
        else:
            entry['anime'] = stock_anime.get(key)
        additions[key] = entry
        print(key, entry['source'], entry.get('behavior_from', original))

    generated = {key: row for key, row in additions.items() if row['source'] != 'za_native'}
    if generated.keys() != additions.keys():
        raise ValueError('A newly inventoried native row requires table-only staging')
    expected = old | additions
    if not OUTPUT.exists():
        C.stage(manifest, receipt, additions, schema, {'inventory_keys': len(targets)},
                baseline=BASELINE, output=OUTPUT, manifest_sha=C.sha(manifest_path.read_bytes()),
                table_sha=C.sha(table_path.read_bytes()), label='mn', new_anime=anime)
    staged = read(OUTPUT / table_path.name)
    assert staged['table'] == expected
    rows = read(OUTPUT / manifest_path.name)['files']
    merged = {row['logical_path']: row['sha256'] for row in rows}
    assert len(merged) == len(rows)
    catalogues = {W.LOGICAL_CATALOGUE, W.LOGICAL_ANIME_CATALOGUE}
    assert all(merged[row['logical_path']] == row['sha256'] for row in manifest['files']
               if row['logical_path'] not in catalogues)
    W16_mount.OVERLAY = OUTPUT
    check = W16_mount.verify()
    print(json.dumps(dict(check, keys=len(expected), added=len(additions),
                          manifest_sha256=C.sha((OUTPUT / manifest_path.name).read_bytes()))))


if __name__ == '__main__':
    main()
