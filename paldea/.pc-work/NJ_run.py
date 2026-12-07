"""Wild Zone 1 Mega replay. --check reads the encounter, learnset and save fixture."""

from functools import partial
import json
from pathlib import Path
import sys
from unittest.mock import patch

import ND_run as nd
from W6S_trainer_shape import learnsets, level_moves
from W9_boss_build import all_rows
from W17_dex import ZA_FILES


SPECIES = 661  # Keep the stock road spawn's flight and field behavior.
FORM = 0
LEVEL = 12
MOVES = (45, 64, 98, 52)  # Growl, Peck, Quick Attack, Ember
PERSONAL = Path('avalon/data/personal_array.bin')


def encounter_fixture(variant):
    schema, _, stock = nd.lh.base.za_table('encount')
    if variant == 'absol':
        source, expected_sha = stock, nd.STOCK_SHA
        personal = ZA_FILES / PERSONAL
    else:
        source, expected_sha = nd.W18_ENCOUNTER.read_bytes(), nd.W18_SHA
        personal = nd.lh.w18.MODS / 'w12-sv-pokemon/romfs' / PERSONAL
    nd.lh.require(nd.digest(source) == expected_sha, 'Source encounter table changed')
    _, waza, _ = nd.lh.base.za_table('waza')
    active = {row['wazaId'] for row in all_rows(waza)}
    learned = learnsets(personal.read_bytes())[SPECIES, FORM]
    nd.lh.require(tuple(level_moves(learned, LEVEL, active)) == MOVES,
                  'Level-12 fallback no longer matches the fixed Fletchling moves')

    table = schema.decode(source, enum_names=False)
    targets = [row for group in table['values'] for row in group['root'] if 'a0102' in row['id']]
    for row in targets:
        row.update(devNo=SPECIES, formNo=FORM, minLevel=LEVEL, maxLevel=LEVEL,
                   oyabunProbability=0.0, oyabunAdditionalLevel=0, holdItem=None,
                   wazaList={f'waza{i}': move for i, move in enumerate(MOVES, 1)})
        row['strengthenValue'] = {'hp': 500, 'atk': 0, 'def': 20, 'spAtk': 0, 'spDef': 20, 'agi': 0}
    encounter = nd.lh.base.encode(schema, table)
    nd.lh.require(len(targets) == 130 and schema.decode(encounter, enum_names=False) == table,
                  'Fixed Wild Zone 1 encounter table did not round-trip')
    spawner = (nd.nc.FIXTURES / 'nc-wz-225-1' / nd.nc.SPAWNER).read_bytes()
    nd.lh.require(nd.digest(spawner) == nd.nc.SPAWNER_SHA, 'NC 20-second spawner table changed')
    return encounter, spawner


def mount(variant, encounter, spawner, value, data):
    state = nd.mount(variant, encounter, spawner, value, data)
    state['nj_spawn'] = state.pop('nd_spawn')
    state['nj_spawn'].update(level=LEVEL, alpha=False, moves=MOVES)
    return state


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('--check', '--run'):
        raise SystemExit('Usage: NJ_run.py (--check | --run) CONTROL.json')
    variant, control, _ = nd.lh.checked_control(Path(sys.argv[2]))
    nd.lh.require(control['label'].startswith(nd.lh.VARIANTS[variant]['prefix'] + 'mega-nj-'),
                  'Expected an NJ label')
    if variant == 'flygon':
        nd.lh.require(nd.lh.control_layer(variant, control) == nd.lh.nf.LAYER,
                      'Flygon requires the real portrait layer')
    encounter, spawner = encounter_fixture(variant)
    if sys.argv[1] == '--check':
        print(json.dumps(dict(encounter_sha256=nd.digest(encounter),
                              spawner_sha256=nd.digest(spawner), moves=MOVES)))
    with patch.object(nd.registry, 'launcher_contract', nd.launcher_contract):
        with patch.object(nd.lh, 'mount', partial(mount, variant, encounter, spawner)):
            return nd.lh.main()


if __name__ == '__main__':
    raise SystemExit(main())
