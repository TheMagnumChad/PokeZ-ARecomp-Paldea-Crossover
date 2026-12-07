"""Index Violet wardrobe source owners and kept uniform descriptor evidence."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
import re

from G_species_asset_census import violet_owners
from O_closed_anchors import PRIVATE, write_private


CODES = 'acc|bag|drs|eyw|ftw|glv|hdw|lgw'
FAMILY = rf'(?:{CODES})[0-9]{{4}}'
PC = re.compile(rf'^arc/chara(?P<kind>model|motion|demo)_pc(?P<folder>p[012]_(?P<family>{FAMILY})_[a-z0-9_]+)(?P<leaf>p[012]_(?P=family)_[a-z0-9_]+\.[a-z0-9]+)\.trpak$')
TEXTURE = re.compile(rf'^arc/charashare(?P<folder>cm_(?P<family>{FAMILY})_[a-z0-9_]+)(?P<leaf>cm_(?P=family)_[a-z0-9_]+\.bntx)\.trpak$')
PHONE = re.compile(r'^arc/charamodel_ob(?P<folder>(?P<family>ob(?:0001|[01]5[0-9]{2}))_phone)(?P<leaf>(?P=family)_00\.trmdl)\.trpak$')
FLAG = re.compile(r'^(?:FSYS_DRESSUP_UNLOCK_|FEVT_SERI_DRESSUP_)')
UNIFORM_RECEIPT = 'd9b8d5d9f328cada4209416f2222f756ccc144a0c455e9afa7b571ea87855c25'


def build():
    raw = (PRIVATE / 'w9/W9-violet-pack-names-01.json').read_bytes()
    families = defaultdict(lambda: {'model_motion_owners': [], 'texture_owners': []})
    context = []
    for name, offset, size in json.loads(raw):
        entry = {'owner': name, 'range': [offset, size]}
        if match := PC.match(name):
            group, prefix = 'model_motion_owners', f"chara/{match['kind']}_pc"
        elif match := TEXTURE.match(name):
            group, prefix = 'texture_owners', 'chara/share'
        elif match := PHONE.match(name):
            group, prefix = 'model_motion_owners', 'chara/model_ob'
        else:
            if re.search(r'^arc/(?:applidata.*dressup|messagedatEnglishcommon(?:dressup|itemname)|.*dressup(?:bag|glasses|hat|shoe|socks))', name):
                context.append(entry)
            continue
        entry['logical_path'] = f"{prefix}/{match['folder']}/{match['leaf']}"
        families[match['family']][group].append(entry)

    entries = [entry for family in families.values() for rows in family.values() for entry in rows]
    indexed = violet_owners({entry['logical_path'] for entry in entries})
    if len(entries) != 535 or any(indexed.get(entry['logical_path']) != [entry['owner']] for entry in entries):
        raise ValueError('One or more wardrobe model, animation or texture paths did not qualify.')

    receipt = (PRIVATE / 'runs/paldea-story-avatar-violet-uniform-model-probe-01/child.log').read_bytes()
    if sha256(receipt).hexdigest() != UNIFORM_RECEIPT:
        raise ValueError('Retained uniform descriptor authority changed.')
    uniform = json.loads(receipt.splitlines()[-1])['models']
    owners = {row['owner'] for row in families['drs0000']['model_motion_owners']}
    if len(uniform) != 2 or not uniform.keys() <= owners or not all(m['mesh_reference_count'] == 3 for m in uniform.values()):
        raise ValueError('Uniform owner or LOD proof changed.')
    exact = {key: {'logical_path': row['logical_path'], 'owner': key, 'references': row['exact_reference_owners']}
             for key, row in uniform.items()}

    flags = json.loads((PRIVATE / 'claude2/W7-violet-flag-inventory-01.json').read_bytes())['names']
    category_counts = Counter('phone' if key.startswith('ob') else key[:3] for key in families)
    assert category_counts.keys() == {'acc', 'bag', 'drs', 'eyw', 'ftw', 'glv', 'hdw', 'lgw', 'phone'}
    assert {'drs0000', 'drs1010', 'drs1013', 'drs1020', 'drs1024', 'drs1025', 'ob0001'} <= families.keys()
    return {'directory_sha256': sha256(raw).hexdigest(), 'counts_by_family_prefix': dict(category_counts),
            'family_entries': dict(families), 'unlock_source_owners': context,
            'candidate_unlock_literals': sorted(name for name in flags if FLAG.match(name)),
            'uniform_descriptor_receipt': UNIFORM_RECEIPT, 'uniform_verified_descriptors': exact,
            'candidate_scope': 'Exact indexed paths and pack owners. Item IDs, palette bindings and unlocks are unverified.'}


if __name__ == '__main__':
    catalogue = build()
    print(json.dumps({'families': catalogue['counts_by_family_prefix'],
                      'owners': sum(len(rows) for v in catalogue['family_entries'].values() for rows in v.values()),
                      'unlock_literals': len(catalogue['candidate_unlock_literals']),
                      'sha256': write_private('L', 'wardrobe_owners_03.json', catalogue)}))
