"""TASK NM: Wild Zone 1 Mega replay = ND route/timing + NJ fixed target (Lv12 non-Alpha Fletchling,
moves 45/64/98/52, no Whirlwind). Send-out is D-pad UP (the up-glyph under the party slot): delibird live-01
f4450 in ball, UP f4490, f4730/f5000 Delibird deployed on the field. R (nj-01b f5340, ND f5750) did not
deploy; ZR opens the catch-ball throw. nm-01 proved ZL locks the Lv12 target from f5955 (partner still in ball).
--check validates without launching. Usage: NM_run.py (--check | --run) CONTROL.json"""

from functools import partial
import json
from pathlib import Path
import sys
from unittest.mock import patch

import NJ_run as nj
from W9_boss_build import all_rows

nd = nj.nd
ND_LEAD = ('900:A:10,2200:STICK_UP:100,2500:A:10,2840:STICK_UP:38,'
           '3160:RSTICK_LEFT:15,3340:ZL:650,3478:ZR:24')

# nm-03 target: the Mega gauge fills by landing moves, and Lv100 Absol one-shots a Lv12 Fletchling.
# Skarmory (Steel/Flying, Z-A dex present) keeps a flying road spawn, resists Slash/Air Slash and
# survives many hits at Lv100; status-only moves (no Whirlwind/Roar), so it cannot phaze or KO the partner.
TANK = dict(species=227, form=0, level=100, moves=(43, 45, 106, 334))  # Leer, Growl, Harden, Iron Defense


def tank_fixture(variant):
    schema, _, stock = nd.lh.base.za_table('encount')
    if variant == 'absol':
        source, expected_sha = stock, nd.STOCK_SHA
    else:
        source, expected_sha = nd.W18_ENCOUNTER.read_bytes(), nd.W18_SHA
    nd.lh.require(nd.digest(source) == expected_sha, 'Source encounter table changed')
    _, waza, _ = nd.lh.base.za_table('waza')
    active = {row['wazaId'] for row in all_rows(waza)}
    nd.lh.require(set(TANK['moves']) <= active, 'NM tank moves are not active in Z-A')
    table = schema.decode(source, enum_names=False)
    targets = [row for group in table['values'] for row in group['root'] if 'a0102' in row['id']]
    nd.lh.require(len(targets) == 130, 'NM expected the 130 a0102 rows')
    for row in targets:
        row.update(devNo=TANK['species'], formNo=TANK['form'], minLevel=TANK['level'],
                   maxLevel=TANK['level'], oyabunProbability=0.0, oyabunAdditionalLevel=0, holdItem=None,
                   wazaList={f'waza{i}': move for i, move in enumerate(TANK['moves'], 1)})
        row['strengthenValue'] = {'hp': 500, 'atk': 0, 'def': 20, 'spAtk': 0, 'spDef': 20, 'agi': 0}
    encounter = nd.lh.base.encode(schema, table)
    nd.lh.require(schema.decode(encounter, enum_names=False) == table, 'NM tank table did not round-trip')
    spawner = (nd.nc.FIXTURES / 'nc-wz-225-1' / nd.nc.SPAWNER).read_bytes()
    nd.lh.require(nd.digest(spawner) == nd.nc.SPAWNER_SHA, 'NC 20-second spawner table changed')
    return encounter, spawner


def tank_mount(variant, encounter, spawner, value, data):
    state = nd.mount(variant, encounter, spawner, value, data)
    state['nm_spawn'] = state.pop('nd_spawn')
    state['nm_spawn'].update(species=TANK['species'], level=TANK['level'], alpha=False, moves=TANK['moves'])
    return state


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('--check', '--run'):
        raise SystemExit('Usage: NM_run.py (--check | --run) CONTROL.json')
    variant, control, edges = nd.lh.checked_control(Path(sys.argv[2]))
    nd.lh.require(control['label'].startswith(nd.lh.VARIANTS[variant]['prefix'] + 'mega-nm-'),
                  'Expected an NM label')
    if variant == 'flygon':
        nd.lh.require(nd.lh.control_layer(variant, control) == nd.lh.nf.LAYER,
                      'Flygon requires the real portrait layer')
    # ND's exact lead-in up to the encounter; no R/ZR after the pre-dawn catch.
    prefix = control['input'].split(',5600:STICK_UP:120,')[0]
    nd.lh.require(prefix in ('900:A:10,2200:STICK_UP:100,2500:A:10,2840:STICK_UP:38,'
                             '3160:RSTICK_LEFT:15,3340:ZL:650,3478:ZR:24', ND_LEAD + ',5340:UP:10')
                  and ',5600:STICK_UP:120,' in control['input'], 'ND lead-in changed')
    holds = [(at, at + d) for at, b, d in edges if b == 'ZL']
    late = [e for e in edges if e[0] > 3500 and e[1] in ('R', 'ZR')]
    # No ZR (catch throw) after the lead-in; R only as the Mega press inside a ZL lock hold (nm-03+).
    nd.lh.require(all(b == 'R' and any(s < at and at + d < t for s, t in holds) for at, b, d in late),
                  'After the lead-in: no ZR, and R only inside a ZL hold')
    profile = control.get('function_profile', {}).get('frames', [0, 0])
    nd.lh.require(0 < profile[1] - profile[0] <= 1400, 'function_profile window must be <= 1400 frames')
    tank = int(control['label'].rsplit('-', 1)[1]) >= 3  # nm-03+: Skarmory tank target
    fixture, mount = (tank_fixture, tank_mount) if tank else (nj.encounter_fixture, nj.mount)
    encounter, spawner = fixture(variant)
    if sys.argv[1] == '--check':
        print(json.dumps(dict(encounter_sha256=nd.digest(encounter), spawner_sha256=nd.digest(spawner),
                              target=TANK if tank else dict(species=661, moves=nj.MOVES))))
    with patch.object(nd.registry, 'launcher_contract', nd.launcher_contract):
        with patch.object(nd.lh, 'mount', partial(mount, variant, encounter, spawner)):
            return nd.lh.main()


if __name__ == '__main__':
    raise SystemExit(main())
