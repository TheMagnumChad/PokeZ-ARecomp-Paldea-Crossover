"""Private Wild Zone 1 Mega replay. --check validates inputs without launching."""

from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from unittest.mock import patch

import LH_run as lh
import NC_w16_run as nc
from AJ_W7_sv_persistence import launcher_contract
import za_academy_area_registry as registry


MOD = 'nd-wz1-mega-target'
W18_MOD = 'w18-custom-probe'
STOCK_SHA = '4e080206c5f88707a1c01c2e3aa78d75ab362f3138e38c8677b2e90583446b49'
W18_SHA = '763e63747825656ce0bb6bf7ea9756aa6ca9830cf869bef7f34993da1d691736'
W18_ENCOUNTER = lh.w18.MODS / W18_MOD / nc.ENCOUNTER
LH_MOUNT = lh.mount


def digest(raw):
    return sha256(raw).hexdigest()


def encounter_fixture(variant):
    schema, _, stock = lh.base.za_table('encount')
    source, source_sha = (stock, STOCK_SHA) if variant == 'absol' else (
        W18_ENCOUNTER.read_bytes(), W18_SHA)
    lh.require(digest(source) == source_sha, 'ND source encounter table changed')
    rows = schema.decode(source, enum_names=False)
    changed = 0
    for group in rows['values']:
        for row in group['root']:
            if 'a0102' in row['id']:
                # Stock form and learnset, with Alpha aggression and enough HP for repeat casts.
                row.update(devNo=661, formNo=0, minLevel=30, maxLevel=30,
                           oyabunProbability=100.0, oyabunAdditionalLevel=0,
                           wazaList=None, holdItem=None)
                row['strengthenValue'] = {'hp': 500, 'atk': 10, 'def': 20, 'spAtk': 10,
                                          'spDef': 20, 'agi': 10}
                changed += 1
    encounter = lh.base.encode(schema, rows)
    lh.require(changed == 130 and schema.decode(encounter, enum_names=False) == rows,
               'ND exact-form encounter table did not round-trip')
    spawner = (nc.FIXTURES / 'nc-wz-225-1' / nc.SPAWNER).read_bytes()
    lh.require(digest(spawner) == nc.SPAWNER_SHA, 'NC 20-second spawner table changed')
    return encounter, spawner


def mount(variant, encounter, spawner, value, data):
    state = LH_MOUNT(value, data)
    mods = data / 'mods'
    encounter_path = mods / W18_MOD / nc.ENCOUNTER
    providers = list(mods.glob(f'*/{nc.ENCOUNTER}'))
    lh.require(providers == ([encounter_path] if variant == 'flygon' else [])
               and not list(mods.glob(f'*/{nc.SPAWNER}')), 'Unexpected encounter or spawner provider')
    target = mods / MOD
    target.mkdir(parents=True, exist_ok=False)
    (target / 'mod.json').write_text(json.dumps(dict(name=MOD, version='1.0', author='ND')),
                                    encoding='utf-8')
    spawner_path = target / nc.SPAWNER
    spawner_path.parent.mkdir(parents=True, exist_ok=False)
    spawner_path.write_bytes(spawner)
    if variant == 'flygon':
        lh.require(digest(encounter_path.read_bytes()) == W18_SHA, 'Mounted W18 encounter changed')
        # W12 mounts may hard-link the sealed file. Replace the private directory entry.
        with NamedTemporaryFile(dir=encounter_path.parent, prefix='ND_', delete=False) as temp:
            temp.write(encounter)
        Path(temp.name).replace(encounter_path)
    else:
        encounter_path = target / nc.ENCOUNTER
        encounter_path.parent.mkdir(parents=True, exist_ok=False)
        encounter_path.write_bytes(encounter)
    lh.require(encounter_path.read_bytes() == encounter and spawner_path.read_bytes() == spawner,
               'ND mounted fixture readback failed')
    state['nd_spawn'] = dict(species=661, form=0, encounter_sha256=digest(encounter),
                             spawner_sha256=digest(spawner))
    return state


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('--check', '--run'):
        raise SystemExit('Usage: ND_run.py (--check | --run) CONTROL.json')
    variant, control, _ = lh.checked_control(Path(sys.argv[2]))
    prefix = lh.VARIANTS[variant]['prefix']
    lh.require(control['label'].startswith(prefix + 'mega-nd-'), 'Expected a fresh ND label')
    encounter, spawner = encounter_fixture(variant)
    if sys.argv[1] == '--check':
        print(json.dumps(dict(encounter_rows=130, encounter_sha256=digest(encounter),
                              spawner_sha256=digest(spawner))))
    with patch.object(registry, 'launcher_contract', launcher_contract):
        with patch.object(lh, 'mount', partial(mount, variant, encounter, spawner)):
            return lh.main()


if __name__ == '__main__':
    raise SystemExit(main())
