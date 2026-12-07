"""W12: drop-in time-of-day and Alpha rules for new Paldea spawn rows (for Task AC, W5 Paldea spawn tables).

Inputs: D:/Games/Paldea/pc-agent-20261114/private/w12/spawn-conditions-01.json (W12_spawn_conditions.py: SV
time-of-day per species/form, keyed by Z-A dev number, so species past #1010 use their remapped slot).
Stock Z-A pattern this copies (decoded from stock pokemon_spawner_data + encount_data, 2026-11-29):
  * A day-only or night-only spawner carries one AND clause in activationCondition[0].element:
      {"param": [{"condition": "time_noon_condition"}]}   (or time_night_condition; op omitted = 0)
    and its activationConditionForUi mirrors the clause with {"condition": "force_condition"}.
    element[] is AND, each element's param[] is OR (e.g. weather: sunny OR clear_sunny OR rainbow).
  * Each encountDataInfoList entry of such a spawner sets appearedTimeCondition 1 (noon) / 2 (night);
    any-time entries omit it. 274 stock entries use it, always matching the spawner's time clause.
    So a spawner must not mix day-only and night-only species: group them (group_entries) and make one
    spawner per group, as stock does (`..._DT` / `..._NT` spawner ids).
  * Ordinary wild encount rows: oyabunProbability 1.0, oyabunAdditionalLevel 9 (457 stock rows; 959 rows never
    Alpha; fixed Alphas use 100 / +9..+10). Every W12 species has an alpha move and _oybn config (alpha audit).
Usage (any Python): import W12_spawn_rules as R
  R.encount_alpha(row)                  -> sets the 1% / +9 fields on an encount row (unless already set)
  R.time_rule(dev, form)                -> None | 'time_noon_condition' | 'time_night_condition'
  R.group_entries(entries, dev_of)      -> {None|cond: [entries]}; dev_of(entry) -> (dev, form)
  R.apply_spawner_time(spawner, cond)   -> adds the clause, UI mirror and appearedTimeCondition
`python W12_spawn_rules.py --check` runs a self-test on synthetic rows (no game files written).
"""
import copy
import json
import sys
from pathlib import Path

import os  # noqa: E402
from sv_source import fixture_or_selected

SOURCE = fixture_or_selected()
EDITION = os.environ.get('W12_EDITION', SOURCE.edition)
if SOURCE.game and EDITION != SOURCE.edition:
    raise ValueError(f'W12_EDITION conflicts with the selected {SOURCE.edition} source')
CONDITIONS = SOURCE.workspace(Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12')) / f'spawn-conditions-02-{EDITION}.json'
APPEARED = {'time_noon_condition': 1, 'time_night_condition': 2}
ALPHA = {'oyabunProbability': 1.0, 'oyabunAdditionalLevel': 9}
_table = None


def _species():
    global _table
    if _table is None:
        receipt = json.loads(CONDITIONS.read_text(encoding='utf-8'))
        if receipt.get('sv_identity') != SOURCE.identity():
            raise ValueError('Spawn conditions belong to a different SV source')
        _table = receipt['species']
    return _table


def time_rule(dev, form=0):
    e = _species().get('%d-%d' % (dev, form)) or _species().get('%d-0' % dev)
    return e['za_time_condition'] if e else None


def encount_alpha(row):
    if row.get('oyabunProbability') is None:
        row.update(ALPHA)
    return row


def group_entries(entries, dev_of):
    groups = {}
    for e in entries:
        groups.setdefault(time_rule(*dev_of(e)), []).append(e)
    return groups


def apply_spawner_time(spawner, cond):
    if cond is None:
        return spawner
    if cond not in APPEARED:
        raise ValueError(cond)
    for key, clause in (('activationCondition', {'condition': cond}),
                        ('activationConditionForUi', {'condition': 'force_condition'})):
        blocks = spawner.setdefault(key, [])
        if not blocks:
            blocks.append({'element': []})
        elements = blocks[0].setdefault('element', [])
        if key == 'activationCondition' and any(p.get('condition', '').startswith('time_')
                                                for el in elements for p in el.get('param', [])):
            raise ValueError('spawner already has a time clause: %s' % spawner.get('id'))
        elements.append({'param': [dict(clause)]})
    for entry in spawner.get('encountDataInfoList', []):
        entry['appearedTimeCondition'] = APPEARED[cond]
    return spawner


def _check():
    found = {k: v['za_time_condition'] for k, v in _species().items() if v['za_time_condition']}
    night = next(k for k, v in found.items() if v == 'time_night_condition')
    stock = {'id': 'id_spn_test_NT', 'activationCondition': [{'element': [{'param': [{'condition': 'force_condition'}]}]}],
             'encountDataInfoList': [{'encountDataId': 'ect_test', 'weight': 100, 'maxCount': 1}]}
    dev, form = (int(x) for x in night.split('-'))
    s = apply_spawner_time(copy.deepcopy(stock), time_rule(dev, form))
    assert s['activationCondition'][0]['element'][-1] == {'param': [{'condition': 'time_night_condition'}]}
    assert s['activationConditionForUi'][0]['element'][-1] == {'param': [{'condition': 'force_condition'}]}
    assert s['encountDataInfoList'][0]['appearedTimeCondition'] == 2
    try:
        apply_spawner_time(s, 'time_noon_condition')
        raise AssertionError('double time clause accepted')
    except ValueError:
        pass
    assert encount_alpha({'devNo': dev})['oyabunProbability'] == 1.0
    assert encount_alpha({'oyabunProbability': 100.0})['oyabunProbability'] == 100.0
    counts = {}
    for v in _species().values():
        counts[str(v['za_time_condition'])] = counts.get(str(v['za_time_condition']), 0) + 1
    print(json.dumps({'ok': True, 'night_example': night, 'species_forms': len(_species()), 'conditions': counts}))


if __name__ == '__main__':
    if '--check' in sys.argv:
        _check()
