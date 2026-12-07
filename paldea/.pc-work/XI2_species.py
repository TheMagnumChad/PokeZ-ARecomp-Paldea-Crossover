"""Compare J candidates to raw Violet and Compass TrainerData numeric fields."""
import csv
import json
from collections import Counter
from pathlib import Path

from J_trainer_batch import PRIVATE, STOCK
from sv_source import read_layered
from violet_compass_trainer_compat import donor
from W9_flat import Schema
from W12_spawn_conditions import TABLES, VERSION_KEY
from W16_flatwalk import Walk

TEMP = Path('D:/Games/Paldea/temp')
TR = STOCK.split('.trpak/', 1)[1]
CAT = 'pokemon/catalog/catalog/poke_resource_table.trpmcatalog'
SPOTS = {'area06_trainer_sch_infant_f', 'area14_trainer_worker_3'}


def compare(raw, projected, schema, names, group):
    rows = schema.decode(raw, enum_names=False)['values']
    assert len(rows) == len(projected)
    diff = []
    counts = Counter()
    for ordinal, (row, raw_row) in enumerate(zip(projected, rows, strict=True)):
        assert row['ordinal'] == ordinal and row['id'] == raw_row['trid']
        assert len(row['team']) == 6
        for i, cell in enumerate(row['team'], 1):
            actual = raw_row.get(f'poke{i}')
            actual = actual if actual and actual['devId'] else None
            expected = (names.get(actual['devId'], actual['devId']), actual['formId']) if actual else None
            candidate = (cell['candidate']['devId'], cell['candidate']['formId']) if cell else None
            counts['occupied' if actual else 'empty'] += 1
            if row['id'] in SPOTS and i == 1:
                print(group, row['id'], actual['devId'], *expected, actual['level'])
            if expected == candidate:
                continue
            if actual is None or candidate is None:
                cause = 'occupancy'
            elif expected[0] != candidate[0] and expected[1] != candidate[1]:
                cause = 'species_and_form'
            elif expected[0] != candidate[0]:
                cause = 'unknown_raw_enum' if isinstance(expected[0], int) else 'species'
            else:
                cause = 'form'
            diff.append([group, row['id'], i, actual['devId'] if actual else '',
                         *(expected or ('', '')), *(candidate or ('', '')), cause])
    print(group, len(rows), dict(counts), dict(Counter(r[-1] for r in diff)))
    return diff


def main():
    wild = {region: f'world/data/encount/pokedata/{stem}/{stem}_array'
            for region, stem in TABLES.items()}
    wanted = [CAT, *[p + ext for p in (TR, *wild.values()) for ext in ('.bin', '.bfbs')]]
    extracted = read_layered(wanted, None, seconds=120, limit=64 << 20)
    schema = Schema(extracted[TR + '.bfbs'][1])
    names, = [e['values'] for e in schema.enums if e['name'] == 'pml.common.DevID']
    data = json.loads((PRIVATE / 'chatgpt/J/trainer_projection.json').read_bytes())['groups']
    diffs = compare(extracted[TR + '.bin'][1], data['violet'], schema, names, 'violet')
    diffs += compare(donor(), data['compass'], schema, names, 'compass')
    with (TEMP / 'xi2-species-diff.tsv').open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t')
        w.writerow(['group', 'trainer', 'slot', 'raw_dev_id', 'raw_symbol', 'raw_form',
                    'projection_symbol', 'projection_form', 'cause'])
        w.writerows(diffs)

    catalog = Walk(extracted[CAT][1]).root()['f1']
    for dev in (745, 829):
        models = sorted({r['f1'] for r in catalog if r['f0'].get('f0') == dev and r.get('f1')})
        print('catalogue', dev, names[dev], models[:4])
    for region, path in wild.items():
        s = Schema(extracted[path + '.bfbs'][1])
        rows = s.decode(extracted[path + '.bin'][1], enum_names=False)['values']
        violet = [r for r in rows if r['versiontable'][VERSION_KEY['violet']]]
        print('wild', region, 'all/violet', len(rows), len(violet),
              '745/829', sum(r['devid'] == 745 for r in violet), sum(r['devid'] == 829 for r in violet))


if __name__ == '__main__':
    main()


