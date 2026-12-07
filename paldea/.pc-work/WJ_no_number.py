"""WJ r9: (a) the species/forms catchable in Paldea's wild (Violet + Compass) that have no Paldea number: where and how
each is caught, and whether the port's National view lists it; (b) the Paldea habitat data file for the dex page.

Inputs: D:/Games/Paldea/temp/wj/paldea-roster.json (WJ_paldea_roster.py), Compass's Paldea pokedata (decoded through
sv_source.read_layered on the validated Compass layer; cached at D:/Games/Paldea/temp/wj/compass-pokedata-paldea.pkl),
BB's decoded place labels (a_w01..a_w27 = pokedata area 1..27, as XT_wild_load), the Compass consumer stage, W12's
remap, and the w17-dex-order views file (view 5 = National).
Writes D:/Games/Paldea/temp/wj/paldea-no-number.tsv and D:/Games/Paldea/temp/wj/paldea-habitat-01.json.
"""
import csv
import json
from pathlib import Path
import pickle
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W17_dex as w  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
TEMP = Path('D:/Games/Paldea/temp/wj')
POKEDATA = 'world/data/encount/pokedata/pokedata/pokedata_array'
VIEWS = PRIVATE / 'w17-dex-order-01/data/w17-dex-views-wj.txt'
PLACE = PRIVATE / 'chatgpt/BB/map-travel-01/host/place.json'
SPECIES = PRIVATE / 'w13/compass-consumers-01/species.json'
TIMES = ('morning', 'noon', 'evening', 'night')


def pokedata():
    cache = TEMP / 'compass-pokedata-paldea.pkl'
    if not cache.is_file():
        from sv_source import compass, read_layered
        from W9_flat import Schema
        src = read_layered([POKEDATA + '.bin', POKEDATA + '.bfbs'], compass(), seconds=300, limit=1 << 30)
        rows = Schema(src[POKEDATA + '.bfbs'][1]).decode(src[POKEDATA + '.bin'][1], enum_names=False)['values']
        cache.write_bytes(pickle.dumps(rows))
    return pickle.loads(cache.read_bytes())


def labels():
    place = json.loads(PLACE.read_text())
    rows = place if isinstance(place, list) else next(v for v in place.values() if isinstance(v, list))
    return {int(r['id'][3:]): r['text'] for r in rows if isinstance(r, dict) and re.fullmatch(r'a_w\d+', str(r.get('id')))}


def time_of(table):
    on = [t for t in TIMES if table.get(t)]
    return 'any' if len(on) == 4 else 'night' if on == ['night'] else 'day' if 'night' not in on else '+'.join(on)


def main():
    rows = [r for r in pokedata() if r['versiontable']['B']]
    names = labels()
    remap = {int(d): s for d, s in json.loads(w.REMAP.read_text(encoding='utf-8'))['map'].items()}
    national = {int(l.split()[2]): int(l.split()[1]) for l in VIEWS.read_text().splitlines() if l.startswith('5 ')}
    sources = {k['key']: k['sources'] for k in json.loads(SPECIES.read_text(encoding='utf-8'))['species']}
    by_key = {}
    for r in rows:
        k = (r['devid'], r['formno'])
        e = by_key.setdefault(k, {'areas': set(), 'levels': [99, 0], 'times': {t: False for t in TIMES},
                                  'where': set(), 'rows': 0})
        e['areas'] |= {int(a) for a in str(r['area']).split(',') if a.strip()}
        e['levels'] = [min(e['levels'][0], r['minlevel']), max(e['levels'][1], r['maxlevel'])]
        for t in TIMES:
            e['times'][t] |= bool(r['timetable'][t])
        e['where'] |= {m for m, on in r['enabletable'].items() if on}
        e['rows'] += 1
    roster = json.loads((TEMP / 'paldea-roster.json').read_text(encoding='utf-8'))
    out = []
    for dev, form, name in roster['catch_no_dex']:
        e = by_key[(dev, form)]
        slot = remap.get(dev, dev)
        src = sources.get(f'{dev}-{form}', {})
        out.append({'dev': dev, 'form': form, 'name': name,
                    'areas': '; '.join(names.get(a, f'area {a}') for a in sorted(e['areas'])),
                    'levels': f"{e['levels'][0]}-{e['levels'][1]}", 'time': time_of(e['times']),
                    'method': 'wild (' + ','.join(sorted(e['where'])) + ')' +
                              (' + fixed symbol' if 'compass_fixed' in src else '') +
                              (' + gift' if 'compass_gift' in src else '') + (' + trade' if 'compass_trade' in src else ''),
                    'compass_only': not any('B' in v.get('version', []) for v in src.get('stock_wild', {}).values()),
                    'national_number': national.get(slot, ''), 'in_national': slot in national})
    with (TEMP / 'paldea-no-number.tsv').open('w', encoding='utf-8', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(out[0]), delimiter='\t')
        wr.writeheader()
        wr.writerows(out)
    habitat = {f'{d}-{f}': {'areas': [names.get(a, f'area {a}') for a in sorted(e['areas'])], 'time': time_of(e['times']),
                            'levels': e['levels'], 'where': sorted(e['where'])}
               for (d, f), e in sorted(by_key.items())}
    (TEMP / 'paldea-habitat-01.json').write_text(json.dumps({'about': 'Paldea wild habitat per Violet dev-form '
        '(Compass pokedata, version B): BB area labels, union of timetable, levels, terrain kinds. For the dex Habitat '
        'line (WJ_dex_order.md r9)', 'rows': habitat}, ensure_ascii=False, indent=1), encoding='utf-8')
    return {'no_number': len(out), 'in_national': sum(o['in_national'] for o in out),
            'compass_only': sum(o['compass_only'] for o in out), 'habitat_keys': len(habitat),
            'time': {t: sum(1 for h in habitat.values() if h['time'] == t) for t in ('any', 'day', 'night')},
            'first10': [(o['name'], o['form'], o['areas'][:40], o['time'], o['national_number']) for o in out[:10]]}


if __name__ == '__main__':
    print(json.dumps(main(), ensure_ascii=False))
