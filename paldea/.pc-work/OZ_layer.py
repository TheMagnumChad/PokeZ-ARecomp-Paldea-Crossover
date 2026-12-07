"""OZ layer for run_unified_za_qa (used through W24_sv_layer's base_layer): mount the W6T tf22 stack, then copy the OZ delta
stage (OZ_stage.py: Arven / Penny battle NPCs, W6C Nemona's tf22 name key) over the mounted W6T mod.

value = {'oz': '<stage under private/chatgpt/OZ>', 'w6t': {<the W6T ingredient: area, travel_position, w6t, ...>}}
Every delta member with a 'before' hash must match the mounted base copy; new members must not already exist."""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
PRIVATE = Path(r'D:\Games\Paldea\pc-agent-20261114\private')
ROOT = PRIVATE / 'chatgpt' / 'OZ'


def _long(p):
    return '\\\\?\\' + str(Path(p).resolve())


def _sha(body):
    from hashlib import sha256
    return sha256(body).hexdigest()


def verify(name):
    m = json.loads(Path(_long(ROOT / name / 'manifest.json')).read_text(encoding='utf-8'))
    for rel, row in m['files'].items():
        body = Path(_long(ROOT / name / 'romfs' / rel)).read_bytes()
        if len(body) != row['bytes'] or _sha(body) != row['sha256']:
            raise ValueError(f'OZ stage member changed: {rel}')
    return m


def mount(value, data):
    import W6T_trainers as w6t
    m = verify(value['oz'])
    if m['base_stage'] != value['w6t']['w6t']:
        raise ValueError('OZ stage was built on a different W6T stage')
    base = w6t.mount(value['w6t'], data)
    dst = Path(data) / 'mods' / w6t.MOD / 'romfs'
    for rel, row in m['files'].items():
        target = _long(dst / rel)
        if row['before']:
            if _sha(Path(target).read_bytes()) != row['before']:
                raise ValueError(f'Expected the W6T copy before OZ: {rel}')
            os.remove(target)
        elif os.path.exists(target):
            raise ValueError(f'OZ member already exists in the W6T mod: {rel}')
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copyfile(_long(ROOT / value['oz'] / 'romfs' / rel), target)
    return {'mode': 'oz', 'base': base, 'oz_files': len(m['files']), 'stage': m['stage']}


def dry_check(value):
    m = verify(value['oz'])
    return {'oz': value['oz'], 'files': len(m['files']), 'sites': [s['who'] for s in m['sites']]}
