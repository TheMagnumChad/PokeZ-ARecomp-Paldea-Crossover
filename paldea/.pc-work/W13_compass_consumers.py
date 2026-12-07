"""W13: what Compass changes for the species, behaviour and Pokédex consumers (W12, W16, W17, BJ), read through the
validated Compass layer (sv_source.compass: built-in delta applied to the player's own Violet).

Outputs (private D:, new stage, never overwrites): private/w13/compass-consumers-01/
  species.json       every (dev, form) key Compass can put in front of the player: wild rosters by region, fixed
                     symbols, gifts, trades, all TrainerData teams; each key with W12 port state and W16 coverage
  dex-distribution.json  Pokédex distribution grids (Paldea, Kitakami, Blueberry) stock vs Compass, per (dev, form),
                     for the W17 habitat consumer, plus the Compass blacklist rows
  manifest.json      inputs (Compass identity, W12 keys and W16 coverage digests) and file digests

  W13_compass_consumers.py            summary, writes nothing
  W13_compass_consumers.py --stage    write the stage
  W13_compass_consumers.py --check    rebuild in memory and compare with the stage
Static only: no game, no compiler, no lock.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = PRIVATE / 'w13' / 'compass-consumers-01'
W12_KEYS = PRIVATE / 'w12' / 'species-keys-01.json'
W16_COVER = PRIVATE / 'w16' / 'W16-spawn-coverage-01.json'
REGIONS = {'paldea': 'pokedata/pokedata_array', 'kitakami': 'pokedata_su1/pokedata_su1_array',
           'blueberry': 'pokedata_su2/pokedata_su2_array'}
DEX = {'paldea': 'distribution_data/distribution_data_array', 'kitakami': 'distribution_data_dlc1/distribution_data_dlc1_array',
       'blueberry': 'distribution_data_dlc2/distribution_data_dlc2_array'}
BLACKLIST = {'paldea': 'blacklist/blacklist_array', 'kitakami': 'blacklist_dlc1/blacklist_dlc1_array',
             'blueberry': 'blacklist_dlc2/blacklist_dlc2_array'}
TABLES = {
    **{f'roster:{r}': f'world/data/encount/pokedata/{p}' for r, p in REGIONS.items()},
    **{f'dex:{r}': f'world/data/ui/pokedex/{p}' for r, p in DEX.items()},
    **{f'blacklist:{r}': f'world/data/ui/pokedex/{p}' for r, p in BLACKLIST.items()},
    'fixed': 'world/data/field/fixed_symbol/fixed_symbol_table/fixed_symbol_table_array',
    'gift': 'world/data/event/event_add_pokemon/eventAddPokemon/eventAddPokemon_array',
    'trade': 'world/data/event/eventTradePokemon/eventTradePokemon_array',
    'trainer': 'world/data/trainer/trdata/trdata_array',
}


def key(dev, form):
    return f'{int(dev)}-{int(form)}'


# ------------------------------------------------------------------------------------------------ pure projections
def roster_keys(rows):
    out = defaultdict(lambda: {'rows': 0, 'version': set()})
    for r in rows:
        k = out[key(r['devid'], r['formno'])]
        k['rows'] += 1
        k['version'].update(v for v in ('A', 'B') if r['versiontable'][v])
    return out


def member_keys(pokes):
    return Counter(key(p['devId'], p['formId']) for p in pokes if p and int(p.get('devId', 0)) > 0)


def trainer_pokes(rows):
    return [r.get(f'poke{i}') for r in rows for i in range(1, 7)]


def grid(rows):
    """{dev-form: sorted [[x, y], ...]} from distribution_data rows (each row = one species' cell list)."""
    out = defaultdict(set)
    for r in rows:
        for cell in r['distribution_data_list']:
            out[key(cell['devNo'], cell['formNo'])].add((cell['gridParam']['x'], cell['gridParam']['y']))
    return {k: sorted(v) for k, v in out.items()}


def dex_delta(stock, compass):
    keys = sorted(set(stock) | set(compass), key=lambda k: tuple(map(int, k.split('-'))))
    rows = []
    for k in keys:
        a, b = set(map(tuple, stock.get(k, []))), set(map(tuple, compass.get(k, [])))
        if a == b:
            continue
        rows.append({'key': k, 'status': 'added' if not a else 'removed' if not b else 'changed',
                     'stock_cells': len(a), 'compass_cells': len(b), 'compass_grid': sorted(map(list, b))})
    return rows


# ------------------------------------------------------------------------------------------------ build
def decode_all(layer):
    from sv_source import read_layered
    from W9_flat import Schema
    paths = [p + e for p in TABLES.values() for e in ('.bin', '.bfbs')]
    comp = read_layered(paths, layer, seconds=300, limit=1 << 30)
    stock = read_layered(paths, None, seconds=300, limit=1 << 30)
    out = {}
    for name, p in TABLES.items():
        schema = Schema(comp[p + '.bfbs'][1])
        out[name] = {side: schema.decode(src[p + '.bin'][1], enum_names=False)['values']
                     for side, src in (('stock', stock), ('compass', comp))}
        out[name]['compass_owner'] = comp[p + '.bin'][0]
    return out


def build():
    from sv_source import compass
    layer = compass()
    t = decode_all(layer)
    w12 = json.loads(W12_KEYS.read_text(encoding='utf-8'))['species']
    w16 = json.loads(W16_COVER.read_text(encoding='utf-8'))
    w16_rows = {r['key']: r for r in w16['rows']}

    sources = defaultdict(dict)
    for region in REGIONS:
        for side in ('stock', 'compass'):
            for k, v in roster_keys(t[f'roster:{region}'][side]).items():
                sources[k].setdefault(f'{side}_wild', {})[region] = {'rows': v['rows'], 'version': sorted(v['version'])}
    for name, pick in (('fixed', lambda rows: [r['pokeDataSymbol'] for r in rows]),
                       ('gift', lambda rows: [r['pokeData'] for r in rows]),
                       ('trade', lambda rows: [r['pokeData'] for r in rows]),
                       ('trainer', trainer_pokes)):
        for side in ('stock', 'compass'):
            for k, n in member_keys(pick(t[name][side])).items():
                sources[k][f'{side}_{name}'] = n

    species = []
    for k in sorted(sources, key=lambda s: tuple(map(int, s.split('-')))):
        src = sources[k]
        if not any(s.startswith('compass_') for s in src):
            continue
        dev = k.split('-')[0]
        info = w12.get(dev, {})
        w16_row = w16_rows.get(k)
        species.append({
            'key': k, 'name': info.get('name'),
            'compass_only': not any(s.startswith('stock_') for s in src),
            'compass_new_wild': sorted(set(src.get('compass_wild', {})) - set(src.get('stock_wild', {}))),
            'sources': {s: v for s, v in sorted(src.items()) if s.startswith('compass_')},
            'za_stock': bool(info.get('in_za_before')), 'w12_ported': bool((info.get('w12') or {}).get('ported')),
            'w16': {'covered': w16_row is not None, 'basis': w16_row and w16_row['basis'],
                    'worlds': w16_row and w16_row['worlds']}})
    wild = [s for s in species if 'compass_wild' in s['sources']]
    report = {
        'compass_keys': len(species), 'compass_only_keys': sum(s['compass_only'] for s in species),
        'compass_wild_keys': len(wild),
        'wild_keys_new_to_a_region': sum(bool(s['compass_new_wild']) for s in wild),
        'wild_keys_without_model': sorted(s['key'] for s in wild if not (s['za_stock'] or s['w12_ported'])),
        'wild_keys_without_w16_record': sorted(s['key'] for s in wild if not s['w16']['covered']),
        'wild_keys_w16_fallback': sorted(s['key'] for s in wild if s['w16']['basis'] == 'fallback_category'),
        'compass_keys_without_model': sum(not (s['za_stock'] or s['w12_ported']) for s in species),
    }
    dex = {}
    for region in DEX:
        g = {side: grid(t[f'dex:{region}'][side]) for side in ('stock', 'compass')}
        delta = dex_delta(g['stock'], g['compass'])
        bl = {side: sorted(json.dumps(r, sort_keys=True) for r in t[f'blacklist:{region}'][side]) for side in ('stock', 'compass')}
        dex[region] = {'stock_keys': len(g['stock']), 'compass_keys': len(g['compass']),
                       'counts': dict(Counter(r['status'] for r in delta)), 'rows': delta,
                       'blacklist': {'stock_rows': len(bl['stock']), 'compass_rows': len(bl['compass']),
                                     'compass': [json.loads(r) for r in bl['compass']]}}
    files = {'species.json': {'report': report, 'species': species},
             'dex-distribution.json': {'about': 'Compass Pokedex distribution grids vs stock, per dev-form; W17 '
                                                'habitat input for the Compass profile', 'regions': dex}}
    bodies = {n: (json.dumps(v, ensure_ascii=False, indent=1) + '\n').encode() for n, v in files.items()}
    manifest = {'kind': 'w13_compass_consumers', 'compass': layer.identity(),
                'inputs': {'w12_species_keys_sha256': sha256(W12_KEYS.read_bytes()).hexdigest(),
                           'w16_coverage_sha256': sha256(W16_COVER.read_bytes()).hexdigest(),
                           'w16_stage': w16.get('stage', {}).get('overlay')},
                'owners': {n: t[n]['compass_owner'] for n in TABLES},
                'report': report, 'dex': {r: {k: v for k, v in d.items() if k not in ('rows', 'blacklist')}
                                          for r, d in dex.items()},
                'files': {n: {'bytes': len(b), 'sha256': sha256(b).hexdigest()} for n, b in bodies.items()}}
    return bodies, manifest


def main(argv):
    bodies, manifest = build()
    if '--stage' in argv:
        if OUT.exists():
            raise FileExistsError(f'{OUT} exists; use a new revision')
        OUT.mkdir(parents=True)
        for n, b in bodies.items():
            (OUT / n).write_bytes(b)
        (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1) + '\n', encoding='utf-8')
    if '--check' in argv:
        staged = json.loads((OUT / 'manifest.json').read_text(encoding='utf-8'))
        same = staged == json.loads(json.dumps(manifest)) and all((OUT / n).read_bytes() == b for n, b in bodies.items())
        print(json.dumps({'stage_equal': same}))
        return 0 if same else 1
    print(json.dumps({'report': {k: (v if not isinstance(v, list) else {'count': len(v), 'first': v[:12]})
                                 for k, v in manifest['report'].items()}, 'dex': manifest['dex']}, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
