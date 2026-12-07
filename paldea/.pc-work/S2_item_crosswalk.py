"""Compare the two retained original ItemID reflections without assigning runtime effects."""

import json
import re

from J_trainer_batch import STOCK, enums
from O_closed_anchors import PRIVATE, write_private
from hashlib import sha256


SOURCES = {
    'violet': (f'w9/violet/decoded/{STOCK}.fbs.txt', '10dd3975cdf97bc0a370481914276ec8dba362498dccb8562316efa101cd81b9'),
    'za': ('w9/za/decoded/world/ik_data/trainer/trdata/trdata_array.fbs.txt',
           '2168aa4f3148ddaa1322255b3f14b9e6a7cd6a1748661c538b6e016cdc2ecb98'),
}


def items(source):
    path, digest = source
    blob = (PRIVATE / path).read_bytes()
    if sha256(blob).hexdigest() != digest:
        raise ValueError('Original ItemID reflection changed')
    return enums(blob.decode('utf-8'), 'ItemID')


def build():
    sv, za = (items(SOURCES[name]) for name in ('violet', 'za'))
    common = sv.keys() & za.keys()
    if (len(sv), len(za), len(common)) != (1091, 632, 437) or any(sv[key] != za[key] for key in common):
        raise ValueError('Unexpected exact ItemID crosswalk')
    groups = {
        'tera_shard': {f'ITEMID_CHENJAA{i}' for i in range(1, 20)},
        'sandwich_ingredient': {name for name, num in sv.items() if 1889 <= num <= 1946},
        'tera_orb': {'ITEMID_TAKARABOORU'},
        'technical_machine': {name for name in sv if re.fullmatch(r'ITEMID_WAZAMASIN\d+', name)},
        'sandwich_item': {'ITEMID_SANDOUICCHI'},
    }
    if list(map(len, groups.values())) != [19, 58, 1, 229, 1]:
        raise ValueError('Unexpected Violet item family size')
    if [len(group & common) for group in groups.values()] != [0, 0, 0, 171, 0]:
        raise ValueError('Unexpected exact target symbol coverage')
    classifications = {name: role for role, names in groups.items() for name in names}
    rows = [{'symbol': key, 'violet_id': number, 'za_id': za.get(key),
             'source_family': classifications.get(key), 'za_gameplay_equivalence': None}
            for key, number in sorted(sv.items(), key=lambda item: (item[1], item[0]))]
    return {'rows': rows, 'counts': {name: {'violet': len(keys), 'za_symbol_matches': len(keys & common)}
                                    for name, keys in groups.items()},
            'sv_only_symbols': len(sv.keys() - za.keys()), 'shared_symbols': len(common),
            'za_only_symbols': len(za.keys() - sv.keys()), 'target_tm_recipe_and_effect_join': None}


if __name__ == '__main__':
    result = build()
    print(json.dumps({'counts': result['counts'], 'sv_only_symbols': result['sv_only_symbols'],
                      'sha256': write_private('S2', 'item_crosswalk_01.json', result)}))
