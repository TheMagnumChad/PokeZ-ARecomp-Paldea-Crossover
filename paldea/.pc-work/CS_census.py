"""Read the selected SV and Compass encounter tables and compare with sealed W12 -02."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from sv_source import compass, fixture_or_selected
from W9_archive import Game
from W9_flat import Schema
from W12_materialize import CATALOG, ZA_ROOT
from W12_schemas import rows_of
from W13_compass_consumers import TABLES
from W13_compass_delta import open_oracle
from W17_w12_02 import SOURCE as BASE, W12, checked_manifest
from W16_flatwalk import Walk
from W5SV_v2_build import OUTBREAK, VIOLET_PACK


WORK = Path('D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CS')
PERSONAL = 'avalon/data/personal_array.bin'
RAIDS = {f'raid:{name}': f'world/data/raid/{name}/{name}_array' for name in
         [f'{prefix}raid_enemy_{star:02d}' for prefix in ('', 'su1_', 'su2_') for star in range(1, 7)]
         + ['delivery_raid_enemy']}
REFERENCES = {k: v for k, v in TABLES.items() if not k.startswith(('dex:', 'blacklist:'))}
REFERENCES.update(RAIDS, event_battle='world/data/battle/eventBattlePokemon/eventBattlePokemon_array',
                  release='world/data/event/s2_sub_012_legend_poke/release_poke/release_poke_array')
RAID_TRAINERS = {f'raid:{name}': f'world/data/raid/{name}/{name}_array'
                 for name in ('raid_trainer_04', 'raid_trainer_05')}
REFERENCES.update(RAID_TRAINERS)
# Own Tempo Rockruff has a distinct personal row and shares the regular resource row.
SHARED = {(744, 1): (744, 0)}


def keys(value):
    if isinstance(value, dict):
        fields = {name.lower(): item for name, item in value.items()}
        dev = next((fields[k] for k in ('devid', 'devno') if k in fields), None)
        form = next((fields[k] for k in ('formid', 'formno') if k in fields), 0)
        if type(dev) is int and dev > 0 and type(form) is int:
            yield dev, form
        for item in value.values():
            yield from keys(item)
    elif isinstance(value, list):
        for item in value:
            yield from keys(item)


def personal_heights(body):
    data = Walk(body)
    out = {}
    for row in rows_of(data):
        _, fields = data.vtable(row)
        if fields[0] and len(fields) > 1 and fields[1] and body[row + fields[1]]:
            offset = row + fields[0]
            out[unpack_from('<HH', body, offset)] = unpack_from('<H', body, offset + 8)[0]
    return out


def personal_keys(body):
    return set(personal_heights(body))


def resource_keys(body):
    out = defaultdict(list)
    for row in Walk(body).root()['f1']:
        key = row['f0']
        if key.get('f0') and row.get('f1'):
            out[(key['f0'], key.get('f1', 0))].append(row)
    return out


def scan():
    source = fixture_or_selected()
    layer = compass(source, allow_partial=True)
    manifest, base_sha = checked_manifest()
    base = resource_keys((BASE / 'romfs' / CATALOG['za']).read_bytes())
    base_personal = personal_keys((BASE / 'romfs' / PERSONAL).read_bytes())
    files = {r['relative_file'] for r in manifest['files']}
    remap = {int(k): v for k, v in json.loads((W12 / 'species-remap-01.json').read_bytes())['map'].items()}
    references, tables, gaps = defaultdict(dict), {}, []
    def record(name, schema, body):
        if schema is None or body is None:
            gaps.append(name)
            return
        current = Counter(keys(Schema(schema).decode(body, enum_names=False)))
        tables[name] = {'references': current.total(), 'unique': len(current)}
        for key, count in current.items():
            references[key][name] = count

    exceptions = {}
    if source.edition == 'violet':
        oracle, members, _ = open_oracle()
        with oracle:
            exceptions = {path + ext: oracle.read('romfs/' + path + ext)
                          for path in RAID_TRAINERS.values() for ext in ('.bin', '.bfbs') if path + ext in members}
    with Game('sv', source=source) as game:
        paths = [path + ext for path in REFERENCES.values() for ext in ('.bin', '.bfbs')]
        owners = game.owners(paths + [CATALOG['violet'], PERSONAL])

        def read(path):
            hits = owners[path]
            if len(hits) > 1:
                raise ValueError(f'Multiple SV owners for {path}')
            return game.read(path, pack=hits[0]) if hits else None

        sv = resource_keys(read(CATALOG['violet']))
        personal_raw = read(PERSONAL)
        present = personal_heights(personal_raw)
        for name, path in REFERENCES.items():
            schema = read(path + '.bfbs')
            stock = read(path + '.bin')
            record(f'stock:{name}', schema, stock)
            record(f'compass:{name}', exceptions.get(path + '.bfbs', schema),
                   exceptions.get(path + '.bin') or layer.read(path + '.bin') or stock)
        read_outbreak = game.read_hash if source.game else lambda key: game._member(VIOLET_PACK, key)[1]
        schema, body = [read_outbreak(k) for k in OUTBREAK]
        for side in ('stock', 'compass'):
            record(f'{side}:outbreak', schema, body)
    missing, unavailable, special = {}, {}, {}
    for (dev, form), refs in sorted(references.items()):
        key = f'{dev}-{form}'
        slot = remap.get(dev, dev) if dev <= 1010 or dev in remap else None
        entries = sv.get(SHARED.get((dev, form), (dev, form)), [])
        base_models = {row['f1'] for row in base.get((slot, form), [])
                       if (BASE / 'romfs/ik_pokemon/data' / row['f1']).is_file() or
                       (ZA_ROOT / 'ik_pokemon/data' / row['f1']).is_file()}
        # Gender differences on a form-0 entry belong to the base species, outside this form revision.
        if (slot, form) in base_personal and base_models and (not form or {row['f1'] for row in entries} <= base_models):
            continue
        if form < 0 or form == 255:
            special[key] = refs
            continue
        record = {'target': [slot, form], 'references': refs}
        if not slot or not entries or (dev, form) not in present or (slot, 0) not in base_personal:
            record.update(sv_model=bool(entries), sv_personal=(dev, form) in present,
                          base_species=(slot, 0) in base)
            unavailable[key] = record
            continue
        record['height'] = present[(dev, form)]
        record['resource_key'] = SHARED.get((dev, form), (dev, form))
        record['models'] = [{
            'stem': row['f1'].split('/')[1], 'gender': row['f0'].get('f2', 0),
            'icon': row['f6'], 'baseline_model': 'romfs/ik_pokemon/data/' + row['f1'] in files,
            'stock_za_model': (ZA_ROOT / 'ik_pokemon/data' / row['f1']).is_file(),
        } for row in entries]
        missing[key] = record
    return {'sv_identity': source.identity(), 'edition': source.edition, 'baseline_sha256': base_sha,
            'compass_sha256': layer.manifest['delta_sha256'], 'sv_personal_sha256': sha256(personal_raw).hexdigest(),
            'tables': tables, 'unread_tables': gaps, 'remap': remap,
            'forms': missing, 'unavailable': unavailable, 'special_values': special}


if __name__ == '__main__':
    result = scan()
    body = json.dumps(result, indent=2).encode()
    (WORK / 'census.json').write_bytes(body)
    print(json.dumps({k: len(result[k]) for k in ('tables', 'unread_tables', 'forms', 'unavailable', 'special_values')}
                     | {'sha256': sha256(body).hexdigest()}))
