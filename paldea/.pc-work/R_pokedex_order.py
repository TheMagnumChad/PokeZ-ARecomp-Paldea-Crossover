"""Project the retained Violet and Z-A original Pokédex index data."""

from collections import defaultdict
from hashlib import sha256
import json

from O_closed_anchors import PRIVATE, write_private
from O_catalogue import read_pinned
from violet_scene_selector import _Budget, _Reader


VIOLET = ('violet-personal-native-81/session/game/dump/lp_violet_personal.bin',
          'cc32b73e978992c91ab09c95285a20060eb688bf2bc46bf4eea6e45365090080')
ZA = ('w12/za-root/avalon/data/personal_array.bin', '7b9bee08230d343f662540c52a9f126de8e5f02e80e482298b8e8f3683cea332')
CONTENTS = ('w12/za-root/world/exl/pokedex_contents_data/pokedex_contents_data/pokedex_contents_data.bin',
            'e7b9a07826d9a464c9754cf6ab2f58944de29946e1d075f3a99b7fac08c40474')


def rows(source, count):
    path, digest = source
    raw = (PRIVATE / path).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError('Cached original Pokédex source changed')
    reader = _Reader(memoryview(raw), _Budget())
    offsets = reader.root.vector(0, count, required=True)
    if len(set(offsets)) != count or len(offsets) != count:
        raise ValueError('Cached original row count or layout changed')
    return [reader.table(at) for at in offsets]


def personal(source, count, slots):
    names = {}
    for row in rows(source, count):
        packed = row.scalar(0, 'I', 0)
        key = packed & 65535, packed >> 16
        if key in names:
            raise ValueError('Duplicate native personal key')
        names[key] = tuple(row.scalar(slot, 'H', 0) for slot in slots)
    return names


def violet_dex(person):
    result = {}
    for region, index, limit in (('paldea', 0, 400), ('kitakami', 1, 200), ('blueberry', 2, 243)):
        buckets = defaultdict(list)
        for (dev, form), values in person.items():
            if (number := values[index]) > 0:
                buckets[number].append((dev, form))
        if sorted(buckets) != list(range(1, limit + 1)) or any(len({key[0] for key in forms}) != 1 for forms in buckets.values()):
            raise ValueError('Unexpected regional Dex number or conflicting species')
        result[region] = [{'number': number, 'dev': keys[0][0], 'forms': sorted(key[1] for key in keys)}
                          for number, keys in sorted(buckets.items())]
    controls = {'paldea': (906, 907, 908, 909, 910, 911, 912, 913, 914),
                'kitakami': (167, 168, 193, 469), 'blueberry': (84, 85, 102)}
    if any(tuple(row['dev'] for row in result[region][:len(expected)]) != expected for region, expected in controls.items()):
        raise ValueError('Violet regional ordering controls changed')
    return result


def za_dex(person):
    result = {'lumiose': [], 'hyperspace': []}
    forms = defaultdict(list)
    for dev, form in person:
        forms[dev].append(form)
    seen = set()
    for sequence, row in enumerate(rows(CONTENTS, 364), 1):
        stored, dev, table = (row.scalar(slot, 'i', 0) for slot in range(3))
        if stored != sequence or dev in seen or table not in (0, 1):
            raise ValueError('Changed Z-A membership order, duplicate or unknown section')
        seen.add(dev)
        number, = person[dev, 0]
        section = ('lumiose', 'hyperspace')[table]
        result[section].append({'number': number, 'membership_file_ordinal': stored, 'dev': dev,
                                'forms_with_this_number': sorted(form for form in forms[dev] if person[dev, form][0] == number)})
    for section, expected in (('lumiose', range(1, 233)), ('hyperspace', range(233, 365))):
        result[section].sort(key=lambda row: row['number'])
        if [row['number'] for row in result[section]] != list(expected):
            raise ValueError('Z-A membership and displayed-number join changed')
    return result


def build():
    violet = personal(VIOLET, 1424, (2, 3, 4))
    za = personal(ZA, 1445, (2,))
    census = read_pinned('chatgpt/G/species_asset_census_01.json',
                         '495364edad83ee0d1c29de55a9d2e06147bbf39f34eb0d08adbd3e25a7f493c2')
    required = {(row['dev'], row['form']) for row in census['rows']}
    return {'violet': violet_dex(violet), 'za': za_dex(za),
            'za_personal_census_followup': {'required_keys': len(required), 'numeric_membership_matches': len(za.keys() & required),
                                            'absent_numeric_keys': sorted(required - za.keys())},
            'cross_title_seen_caught_write_join': None}


if __name__ == '__main__':
    data = build()
    print(json.dumps({'counts': {title: {region: len(rows) for region, rows in data[title].items()}
                                for title in ('violet', 'za')},
                      'za_personal_numeric_matches': data['za_personal_census_followup']['numeric_membership_matches'],
                      'sha256': write_private('R', 'dex_order_01.json', data)}))
