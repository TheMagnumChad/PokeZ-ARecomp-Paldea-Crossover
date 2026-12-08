"""W16 spawn coverage: every species W5/W5SV can spawn in Paldea (and the DLC worlds) gets a Z-A behaviour record.

W5/W5SV keep creation in Z-A (the Z-A spawner creates; SV rules only place), so a spawned SV species behaves the
way its wild_single record says (aiTags Warlike / Gentle* / Cowardice / Torpor*, sight/hearing, home range). A
spawned key with no record falls back to the loader default, which TR-W16 showed is aggressive. This tool:

  1. inventories every key that can be spawned or placed:
       - p1_wrld: W12 spawn-conditions-02 (Violet + Scarlet) rows in region paldea, plus every devNo/formNo the
         AO W5 layers (ao-w5-<edition>-world / -poco, the rows W5SV places) actually carry;
       - p1_dk1b (Kitakami) / p1_db2b (Blueberry): spawn-conditions-02 rows in regions kitakami / blueberry
         (no W5 layer exists for them yet; these are the rows a DLC W5 layer would draw from);
       - W12 -02 additions: the 7 forms past #1010 and the ride builds (species-remap-forms-w12-sv-pokemon-02.json);
       - W18 custom species and forms (species-custom-01.json), including Mega Flygon;
       - Z-A Mega forms of spawnable species (stock records, kept as stock).
  2. resolves each key against the sealed W16 v2 table (BL, Violet 4.0.0 behaviour + BA donors), and fills any
     gap with W16's own precedence: Z-A exact record > another Z-A form > a Violet sibling form > group default;
  3. writes a coverage report (basis per key; every key whose behaviour is a fallback is listed);
  4. stages a layered overlay `private/w16/overlay-v3-spawn` = sealed v2 files byte for byte + generated records
     for the filled keys + merged catalogues. v2 is pinned and only read; v3 is a new folder (refuses to overwrite).

Alpha: Z-A has no alpha-specific wild_single record (stock stems are all <dev>_<form>_00 and no aiTag names the
alpha); an alpha uses its species record and gets alpha size/level from the encounter row (oyabunProbability /
oyabunAdditionalLevel). The report checks that every AO W5 row carries the stock alpha values.

Static only: no game, no lock, no compiler. Generated game components stay on D:.
Usage (Codex 3.12 or Tera Python):
  W16_spawn_cover.py --self-test   pure-Python checks on synthetic data + pins
  W16_spawn_cover.py --check       inventory + resolution + report, writes nothing on D:
  W16_spawn_cover.py stage         also stages overlay-v3-spawn (W16_OVERLAY=<that dir> mounts it via W16_mount)
"""
import collections
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.pop('W16_OVERLAY', None)  # W16_behavior paths must resolve to the stock inputs, not an overlay
import W16_behavior as W  # noqa: E402
from W16_flatbuild import catalogue, chara_anime_db, wild_single_db  # noqa: E402
from W16_flatwalk import Walk  # noqa: E402

from sv_source import PRIVATE
V2 = PRIVATE / 'w16/overlay-v2'
V2_MANIFEST_SHA = 'a23f43aa8e5808bed7879a6bc1826af0e4f6e29e71e5021dfafbe4800d4f6d2f'
V2_TABLE_SHA = '4a3018b3774a809af312095224bc25d839a84015ab77ac80c9974f8b8427b233'
V3 = PRIVATE / 'w16/overlay-v3-spawn'
W12 = PRIVATE / 'w12'
W12_02_MANIFEST_SHA = '27f5822ac737a82d9baa3aeef8ef02788547f8d741e6b768ad279b2cddcdb116'
EDITIONS = ('violet', 'scarlet')
WORLDS = {'paldea': 'p1_wrld', 'kitakami': 'p1_dk1b', 'blueberry': 'p1_db2b'}
ENCOUNT = 'world/ik_data/field/pokemon/encount_data/encount_data/encount_data_array'
REPORT_MD = PRIVATE / 'w16' / 'W16_spawn_coverage.md'
REPORT_JSON = PRIVATE / 'w16/W16-spawn-coverage-01.json'
# W13 (2026-11-30): `--compass` adds every wild key of the Compass rosters (W13_compass_consumers stage, read through
# the validated Compass layer) and the AO Compass layers to the inventory, and stages a NEW overlay. v3 is untouched.
COMPASS = '--compass' in sys.argv
W13_SPECIES = PRIVATE / 'w13/compass-consumers-01/species.json'
if COMPASS:
    V3 = PRIVATE / 'w16/overlay-v4-compass'
    REPORT_MD = PRIVATE / 'w16' / 'W16_spawn_coverage_compass.md'
    REPORT_JSON = PRIVATE / 'w16/W16-spawn-coverage-compass-01.json'
STOCK_ALPHA = {'oyabunProbability': 1, 'oyabunAdditionalLevel': 9}
WEAK = 0.5  # learned temperament with model posterior below this is reported as weak (not a fallback)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def key_of(dev, form):
    return f'{int(dev)}-{int(form)}'


def sort_key(k):
    return tuple(int(x) for x in k.split('-'))


# ---------------------------------------------------------------- inventory
def ao_rows(edition, profile=''):
    """devNo/formNo and alpha values of the encounter rows the AO W5 layers add (ect_bd_*), per layer."""
    from W9_flat import Schema
    from AO_merge_tables import groups
    schema = Schema((PRIVATE / 'w9/za/files' / (ENCOUNT + '.bfbs')).read_bytes())
    out = {}
    for layer in ('world', 'poco'):
        name = f'ao-w5-{edition}{profile}-{layer}'
        path = PRIVATE / f'w5/ao-spawn-02-{edition}{profile}' / name / 'mods' / name / 'romfs' / (ENCOUNT + '.bin')
        if not path.exists():
            out[layer] = None
            continue
        rows = [r for g in groups(schema.decode(path.read_bytes(), enum_names=False)) for r in g
                if str(r['id']).startswith('ect_bd_')]
        out[layer] = {'sha256': sha(path), 'rows': [(key_of(r['devNo'], r['formNo']),
                                                    r.get('oyabunProbability'), r.get('oyabunAdditionalLevel'))
                                                   for r in rows]}
    return out


def inventory():
    """key -> {'worlds': set, 'origins': set} for every key that can be spawned/placed or that W12/W18 add."""
    inv = collections.defaultdict(lambda: {'worlds': set(), 'origins': set()})
    receipts = {}
    for edition in EDITIONS:
        path = W12 / f'spawn-conditions-02-{edition}.json'
        receipts[path.name] = sha(path)
        for key, row in json.loads(path.read_text(encoding='utf-8'))['species'].items():
            for region in row['regions']:
                inv[key]['worlds'].add(WORLDS[region])
                inv[key]['origins'].add(f'sv-{edition}-{region}')
    alpha = collections.Counter()
    for edition in EDITIONS:
        for layer, data in ao_rows(edition).items():
            if data is None:
                continue
            receipts[f'ao-w5-{edition}-{layer}'] = data['sha256']
            for key, prob, extra in data['rows']:
                inv[key]['worlds'].add('p1_wrld')
                inv[key]['origins'].add(f'w5-ao-{edition}-{layer}')
                alpha['stock' if (prob, extra) == tuple(STOCK_ALPHA.values()) else f'{prob}/{extra}'] += 1
    if COMPASS:
        receipts['w13-compass-species'] = sha(W13_SPECIES)
        for row in json.loads(W13_SPECIES.read_text(encoding='utf-8'))['species']:
            for region in row['sources'].get('compass_wild', {}):
                inv[row['key']]['worlds'].add(WORLDS[region])
                inv[row['key']]['origins'].add(f'compass-{region}')
        for layer, data in ao_rows('violet', '-compass').items():
            if data is None:
                raise SystemExit('AO Compass layers are not staged (AO_build_spawns.py ao-spawn-02 --compass)')
            receipts[f'ao-w5-violet-compass-{layer}'] = data['sha256']
            for key, prob, extra in data['rows']:
                inv[key]['worlds'].add('p1_wrld')
                inv[key]['origins'].add(f'w5-ao-violet-compass-{layer}')
                alpha['stock' if (prob, extra) == tuple(STOCK_ALPHA.values()) else f'{prob}/{extra}'] += 1
    forms = json.loads((W12 / 'species-remap-forms-w12-sv-pokemon-02.json').read_text(encoding='utf-8'))['forms']
    receipts['species-remap-forms-w12-sv-pokemon-02.json'] = sha(W12 / 'species-remap-forms-w12-sv-pokemon-02.json')
    for sv_key, row in forms.items():
        if row.get('ok'):
            inv[row['slot_form']]['origins'].add('w12-02-form')
    custom = json.loads((W12 / 'species-custom-01.json').read_text(encoding='utf-8'))
    receipts['species-custom-01.json'] = sha(W12 / 'species-custom-01.json')
    for slot in custom.get('species', {}):
        inv[f'{slot}-0']['origins'].add('w18-custom-species')
    for key, row in custom.get('forms', {}).items():
        inv[key]['origins'].add('w18-' + row.get('kind', 'form'))
        if row.get('spawn_share'):
            inv[key]['worlds'].add('p1_wrld')  # W18 variant forms share their species' spawn rows
    return inv, receipts, dict(alpha)


def add_za_untagged(inv, za):
    """Z-A's stock records with no temperament (Mega forms and a few legendary forms) of inventoried species."""
    devs = {sort_key(k)[0] for k, v in inv.items() if v['worlds']}
    for key, z in za.items():
        if z['dev'] in devs and not z['temperament']:
            inv[key]['origins'].add('za-stock-untagged')


# ---------------------------------------------------------------- resolution
def basis(entry):
    """What the behaviour is chosen from: native Z-A data, Violet's own wild AI, or a fallback."""
    if entry.get('basis'):
        return entry['basis']
    source = entry['source'].removeprefix('remap:')
    if source.startswith('compass:'):
        return {'single': 'compass_wild_ai', 'group': 'compass_group_ai',
                'special': 'compass_special_ai'}[source.split(':')[1]]
    if source.startswith('compass_counterpart:'):
        return 'compass_counterpart'
    src = entry['source'].split(':')[-1]
    if entry.get('spawn_fill'):
        src = entry['spawn_fill']
    if entry.get('hand'):
        return 'reviewed_hand'
    if src in ('za_native', 'za_form'):
        return 'za_record'
    if src == 'learned':
        return 'sv_wild_ai'
    if src == 'sv_form':
        return 'sv_wild_ai_sibling'
    if src == 'mega_stock':
        return 'za_mega_stock'
    return 'fallback_' + src


def resolve(inv, table, za, group_default):
    """Return (entries for every inventoried key, list of filled keys). Never changes a v2 row."""
    out, filled = {}, []
    za_by_dev = collections.defaultdict(list)
    for k, z in za.items():
        if z['temperament']:
            za_by_dev[z['dev']].append(k)
    for key in sorted(inv, key=sort_key):
        dev, form = sort_key(key)
        if key in table:
            out[key] = table[key]
            continue
        if key in za and not za[key]['temperament']:
            out[key] = {'dev': dev, 'form': form, 'source': 'mega_stock', 'temperament': None,
                        'record': za[key]['record'], 'analog': key}
            continue
        entry = {'dev': dev, 'form': form, 'locomotion': None, 'sv_features': None, 'sv_sha256': None}
        siblings = sorted((e for e in table.values() if e['dev'] == dev and e.get('sv_features')),
                          key=lambda e: e['form'])
        if key in za and za[key]['temperament']:
            entry.update(spawn_fill='za_native', temperament=za[key]['temperament'], record=za[key]['record'],
                         analog=key)
        elif za_by_dev.get(dev):
            other = sorted(za_by_dev[dev], key=sort_key)[0]
            entry.update(spawn_fill='za_form', temperament=za[other]['temperament'], record=za[other]['record'],
                         analog=other)
        elif siblings:
            sib = siblings[0]
            entry.update(spawn_fill='sv_form', temperament=sib['temperament'], record=sib['record'],
                         analog=sib['analog'], locomotion=sib['locomotion'], sv_sibling=key_of(sib['dev'], sib['form']))
        else:
            record, analog = group_default
            entry.update(spawn_fill='category', temperament=W.temperament(record['aiTags']), record=record,
                         analog=analog)
        entry['source'] = 'spawn_cover:' + entry['spawn_fill']
        out[key] = entry
        filled.append(key)
    return out, filled


def anime_for(entry, anime):
    stem_key = key_of(entry['dev'], entry['form'])
    if anime.get(stem_key):
        return None, 'za_native'
    same = sorted((k for k, r in anime.items() if r and sort_key(k)[0] == entry['dev']), key=sort_key)
    if same:
        return anime[same[0]], 'za_form:' + same[0]
    loco = entry.get('locomotion') or 'land'
    return W.LOCOMOTION_ANIME[loco], 'locomotion:' + loco


# ---------------------------------------------------------------- report
def report(inv, entries, filled, alpha, receipts, table_stats):
    rows = []
    for key in sorted(entries, key=sort_key):
        e = entries[key]
        rows.append({'key': key, 'worlds': sorted(inv[key]['worlds']), 'origins': sorted(inv[key]['origins']),
                     'source': e['source'], 'basis': basis(e), 'temperament': e.get('temperament'),
                     'tags': (e.get('record') or {}).get('aiTags'), 'analog': e.get('analog'),
                     'rule': e.get('rule'), 'confidence': e.get('confidence'),
                     'locomotion': e.get('locomotion'), 'filled_here': key in filled})
        if inv[key].get('fixed'):
            rows[-1]['fixed'] = True
    by_world = {w: collections.Counter() for w in WORLDS.values()}
    for r in rows:
        for w in r['worlds']:
            by_world[w][r['basis']] += 1
    fallbacks = [r for r in rows if r['basis'].startswith('fallback_')]
    weak = [r for r in rows if r['basis'] == 'sv_wild_ai' and r['confidence'] is not None
            and r['confidence'] < WEAK and r['rule'] == 'model']
    return {'about': 'W16 spawn coverage (W16_spawn_cover.py)', 'inputs': receipts, 'v2_table': table_stats,
            'keys': len(rows), 'spawnable_keys': sum(1 for r in rows if r['worlds'] or r.get('fixed')),
            'by_world': {w: dict(c) for w, c in by_world.items()},
            'by_basis': dict(collections.Counter(r['basis'] for r in rows)),
            'temperament_spawnable': dict(collections.Counter(r['temperament'] for r in rows
                                                               if r['worlds'] or r.get('fixed'))),
            'filled_here': filled, 'fallback_keys': fallbacks, 'weak_model_keys': weak,
            'ao_alpha_values': alpha, 'rows': rows}


def names():
    """Slot -> species name as the combined game uses it (remapped slots past #1010 and W18 slots resolved)."""
    out = {}
    for line in W.MONSNAMES.read_text(encoding='utf-8-sig').splitlines():
        cols = line.split('\t')
        if cols and cols[0].strip().isdigit():
            out[int(cols[0])] = cols[-1].strip()
    for sv_dev, slot in json.loads((W12 / 'species-remap-01.json').read_text(encoding='utf-8'))['map'].items():
        out[int(slot)] = out.get(int(sv_dev), f'SV {sv_dev}') + f' (SV {sv_dev})'
    custom = json.loads((W12 / 'species-custom-01.json').read_text(encoding='utf-8'))
    for slot, row in custom.get('species', {}).items():
        out[int(slot)] = row['name'] + ' (W18)'
    return out


def markdown(rep):
    nm = names()

    def label(r):
        return f"`{r['key']}` {nm.get(sort_key(r['key'])[0], '?')}"
    lines = ['# W16 spawn coverage (generated by `W16_spawn_cover.py`)', '',
             'Every key W5/W5SV can spawn in Paldea `p1_wrld` (W12 spawn conditions for Violet and Scarlet plus the '
             'AO W5 layers\' actual rows), the DLC worlds `p1_dk1b` / `p1_db2b` (SV Kitakami / Blueberry rows), the '
             'W12 -02 forms and the W18 custom slots, resolved against the sealed W16 v2 table. Basis: `za_record` = '
             'Z-A\'s own record for the species; `sv_wild_ai` = Violet\'s own wild AI record mapped to the nearest Z-A '
             'temperament/record; `sv_wild_ai_sibling` = another Violet form\'s record; `reviewed_hand` = reviewed '
             'override; `za_mega_stock` = Z-A\'s stock Mega record (kept); `fallback_*` = no SV wild record.', '',
             f"Keys: {rep['keys']} (spawnable {rep['spawnable_keys']}). Filled by this pass: "
             f"{', '.join('`%s`' % k for k in rep['filled_here']) or 'none'}.", '',
             '| world | ' + ' | '.join(sorted(rep['by_basis'])) + ' |',
             '|---|' + '---:|' * len(rep['by_basis'])]
    for w, c in rep['by_world'].items():
        lines.append(f'| {w} | ' + ' | '.join(str(c.get(b, 0)) for b in sorted(rep['by_basis'])) + ' |')
    lines += ['', f"Spawnable temperaments: {rep['temperament_spawnable']}. AO W5 rows' alpha values: "
              f"{rep['ao_alpha_values']} (stock = oyabunProbability 1 / +9; alphas reuse the species record).", '',
              f"## Fallback behaviour ({len(rep['fallback_keys'])} keys)", '',
              'No Violet wild record exists for these (story, gift, starter, legendary, ride or custom keys); the '
              'temperament is the group default unless a reviewed hand override applies.', '',
              '| key | worlds | origins | source | temperament | analog |', '|---|---|---|---|---|---|']
    for r in rep['fallback_keys']:
        lines.append(f"| {label(r)} | {', '.join(r['worlds']) or '-'} | {', '.join(r['origins'])} | {r['source']} "
                     f"| {r['temperament']} | {r['analog']} |")
    spawn_fb = [r for r in rep['fallback_keys'] if r['worlds']]
    lines += ['', f'Spawnable keys with a fallback: {len(spawn_fb)}.', '',
              f"## Weak model picks ({len(rep['weak_model_keys'])} spawnable-or-added keys, posterior < {WEAK})", '',
              'Behaviour comes from Violet data, but the Violet→Z-A model was unsure; candidates for a reviewed donor.', '',
              '| key | worlds | temperament | confidence | analog |', '|---|---|---|---:|---|']
    for r in rep['weak_model_keys']:
        lines.append(f"| {label(r)} | {', '.join(r['worlds']) or '-'} | {r['temperament']} | {r['confidence']} "
                     f"| {r['analog']} |")
    hand = [r for r in rep['rows'] if r['basis'] == 'reviewed_hand']
    lines += ['', f'## Reviewed hand overrides ({len(hand)})', '',
              ', '.join(f"{label(r)} {r['temperament']}" for r in hand) or 'none',
              '', f"## Added keys (W12 -02 forms, W18 custom)", '',
              '| key | origins | basis | temperament | analog |', '|---|---|---|---|---|']
    for r in rep['rows']:
        if any(o.startswith(('w12-02', 'w18')) for o in r['origins']):
            lines.append(f"| {label(r)} | {', '.join(r['origins'])} | {r['basis']} | {r['temperament']} "
                         f"| {r['analog']} |")
    lines += ['', 'Inputs (SHA-256): ' + ', '.join(f'{k} `{v[:12]}…`' for k, v in rep['inputs'].items()), '']
    return '\n'.join(lines)


# ---------------------------------------------------------------- staging
def stage(entries, filled, schema):
    if V3.exists():
        raise SystemExit(f'{V3} exists; v3 is sealed once staged (stage into a new folder instead)')
    v2 = json.loads((V2 / 'overlay-manifest.json').read_text(encoding='utf-8'))
    rows, generated, anime_added = [], [], []
    v2_cat = v2_anime_cat = None
    files = {}
    for row in v2['files']:
        body = (V2 / row['relative_file']).read_bytes()
        if len(body) != row['size'] or hashlib.sha256(body).hexdigest() != row['sha256']:
            raise SystemExit('v2 file changed: ' + row['logical_path'])
        if row['logical_path'] == W.LOGICAL_CATALOGUE:
            v2_cat = Walk(body).root()['f0']
        elif row['logical_path'] == W.LOGICAL_ANIME_CATALOGUE:
            v2_anime_cat = Walk(body).root()['f0']
        else:
            files[row['logical_path']] = body
    _, anime = W.za_anime()
    anime_schema = W.Schema((W.ANIME_DIR / '0001_00_00.bfbs').read_bytes())
    for key in filled:
        e = entries[key]
        stem = f"{e['dev']:04d}_{e['form']:02d}_00"
        logical = W.LOGICAL_DIR + stem + '.bin'
        if stem in v2_cat or (W.ZA_DIR / (stem + '.bin')).exists() or logical in files:
            raise SystemExit(f'{key}: stem already present; refusing to replace')
        body = wild_single_db(e['record'])
        if json.dumps(schema.decode(body)['root'][0], sort_keys=True) != json.dumps(e['record'], sort_keys=True):
            raise SystemExit(f'{key}: record does not decode back')
        files[logical] = body
        generated.append(stem)
        rec, src = anime_for(e, anime)
        e['anime_source'] = src
        a_logical = W.LOGICAL_ANIME_DIR + stem + '.bin'
        if rec is not None and stem not in v2_anime_cat and a_logical not in files:
            body = chara_anime_db(rec)
            if anime_schema.decode(body)['root'][0] != rec:
                raise SystemExit(f'{key}: chara_anime does not decode back')
            files[a_logical] = body
            anime_added.append(stem)
            e['anime'] = rec
    stems = sorted(set(v2_cat) | set(generated))
    anime_stems = sorted(set(v2_anime_cat) | set(anime_added))
    files[W.LOGICAL_CATALOGUE] = catalogue(stems)
    files[W.LOGICAL_ANIME_CATALOGUE] = catalogue(anime_stems)
    if Walk(files[W.LOGICAL_CATALOGUE]).root()['f0'] != stems or \
            Walk(files[W.LOGICAL_ANIME_CATALOGUE]).root()['f0'] != anime_stems:
        raise SystemExit('merged catalogue does not read back')
    tmp = V3.with_name(V3.name + '.partial')
    if tmp.exists():
        shutil.rmtree(tmp)
    for logical in sorted(files):
        relative = f'mods/{W.MOD}/romfs/{logical}'
        (tmp / relative).parent.mkdir(parents=True, exist_ok=True)
        (tmp / relative).write_bytes(files[logical])
        rows.append({'logical_path': logical, 'relative_file': relative, 'size': len(files[logical]),
                     'sha256': hashlib.sha256(files[logical]).hexdigest()})
    stock = Walk(W.ZA_CATALOGUE.read_bytes()).root()['f0']
    stock_anime = Walk(W.ANIME_CATALOGUE.read_bytes()).root()['f0']
    manifest = dict(v2, kind='w16_overworld_behavior_overlay', files=rows,
                    generated_records=sum(1 for l in files if l.startswith(W.LOGICAL_DIR)),
                    catalogue_stems=len(stems), catalogue_added_stems=len(set(stems) - set(stock)),
                    generated_anime_records=sum(1 for l in files if l.startswith(W.LOGICAL_ANIME_DIR)),
                    anime_catalogue_stems=len(anime_stems), stock_anime_catalogue_stems=len(stock_anime),
                    layered_on={'overlay': 'overlay-v2', 'manifest_sha256': V2_MANIFEST_SHA,
                                'table_sha256': V2_TABLE_SHA},
                    spawn_cover_added=generated, spawn_cover_anime_added=anime_added)
    (tmp / 'overlay-manifest.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    table = json.loads((V2 / 'W16-behavior-table.json').read_text(encoding='utf-8'))
    for key in filled:
        table['table'][key] = entries[key]
    table['spawn_cover'] = {'added': filled, 'layered_on': V2_MANIFEST_SHA}
    (tmp / 'W16-behavior-table.json').write_text(json.dumps(table, indent=1, ensure_ascii=False), encoding='utf-8')
    tmp.rename(V3)
    return {'overlay': str(V3), 'manifest_sha256': sha(V3 / 'overlay-manifest.json'), 'files': len(rows),
            'added_records': generated, 'added_anime': anime_added,
            'table_sha256': sha(V3 / 'W16-behavior-table.json')}


# ---------------------------------------------------------------- main
def load():
    if sha(V2 / 'overlay-manifest.json') != V2_MANIFEST_SHA or sha(V2 / 'W16-behavior-table.json') != V2_TABLE_SHA:
        raise SystemExit('W16 v2 overlay is not the pinned seal')
    if sha(W12 / 'mods/w12-sv-pokemon-02/overlay-manifest.json') != W12_02_MANIFEST_SHA:
        raise SystemExit('W12 -02 is not the pinned build')
    v2 = json.loads((V2 / 'W16-behavior-table.json').read_text(encoding='utf-8'))
    schema, za = W.za_records()
    recs = collections.Counter(json.dumps(z['record'], sort_keys=True) for z in za.values() if z['temperament'])
    rec = recs.most_common(1)[0][0]
    analog = min((k for k, z in za.items() if json.dumps(z['record'], sort_keys=True) == rec), key=sort_key)
    return v2, schema, za, (json.loads(rec), analog)


def run(do_stage):
    v2, schema, za, default = load()
    inv, receipts, alpha = inventory()
    add_za_untagged(inv, za)
    receipts['w16-overlay-v2'] = V2_MANIFEST_SHA
    receipts['w12-sv-pokemon-02'] = W12_02_MANIFEST_SHA
    entries, filled = resolve(inv, v2['table'], za, default)
    rep = report(inv, entries, filled, alpha, receipts, {'rows': len(v2['table']), 'sha256': V2_TABLE_SHA})
    missing = [k for k in inv if k not in entries]
    if missing:
        raise SystemExit(f'unresolved keys: {missing}')
    out = {k: rep[k] for k in ('keys', 'spawnable_keys', 'by_world', 'by_basis', 'temperament_spawnable',
                               'filled_here', 'ao_alpha_values')}
    out['fallback_keys'] = len(rep['fallback_keys'])
    out['spawnable_fallback_keys'] = sum(1 for r in rep['fallback_keys'] if r['worlds'])
    out['weak_model_keys'] = len(rep['weak_model_keys'])
    REPORT_MD.write_text(markdown(rep), encoding='utf-8')
    if do_stage:
        out['stage'] = stage(entries, filled, schema)
        rep['stage'] = out['stage']
        REPORT_JSON.write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding='utf-8')
        out['report_json'] = str(REPORT_JSON)
    out['report_md'] = str(REPORT_MD)
    print(json.dumps(out, indent=1))


def self_test():
    # synthetic resolution: precedence, mega stock, no change to existing rows
    rec = {'aiTags': ['State_usually', 'Warlike', 'WildTeam'], 'homerange': 30.0, 'reaction': {}, 'version': 4}
    gen = {'aiTags': ['State_usually', 'Gentle', 'Gentle1', 'WildTeam'], 'homerange': 20.0, 'reaction': {}, 'version': 4}
    za = {'664-0': {'dev': 664, 'form': 0, 'record': gen, 'temperament': 'Gentle'},
          '3-1': {'dev': 3, 'form': 1, 'record': {'aiTags': None}, 'temperament': None}}
    table = {'921-0': {'dev': 921, 'form': 0, 'source': 'learned', 'temperament': 'Warlike', 'record': rec,
                       'analog': '444-0', 'sv_features': {'x': 1}, 'locomotion': 'land', 'confidence': 0.9,
                       'rule': 'model'}}
    inv = collections.defaultdict(lambda: {'worlds': set(), 'origins': set()})
    for k in ('921-0', '921-3', '664-18', '3-1', '5000-0'):
        inv[k]['worlds'].add('p1_wrld')
    entries, filled = resolve(inv, table, za, (rec, '1-0'))
    assert entries['921-0'] is table['921-0']
    assert entries['664-18']['spawn_fill'] == 'za_form' and entries['664-18']['analog'] == '664-0'
    assert entries['921-3']['spawn_fill'] == 'sv_form' and entries['921-3']['sv_sibling'] == '921-0'
    assert entries['3-1']['source'] == 'mega_stock' and basis(entries['3-1']) == 'za_mega_stock'
    assert entries['5000-0']['spawn_fill'] == 'category' and basis(entries['5000-0']) == 'fallback_category'
    assert filled == ['664-18', '921-3', '5000-0'], filled
    assert basis(dict(table['921-0'], source='remap:learned')) == 'sv_wild_ai'
    assert basis({'source': 'custom:category'}) == 'fallback_category'
    assert basis({'source': 'category', 'hand': True}) == 'reviewed_hand'
    rep = report(inv, entries, filled, {}, {}, {})
    assert [r['key'] for r in rep['fallback_keys']] == ['5000-0']
    assert anime_for({'dev': 9999, 'form': 0, 'locomotion': 'bird'}, {})[1] == 'locomotion:bird'
    assert anime_for({'dev': 664, 'form': 18}, {'664-0': {'ground': [1]}})[1] == 'za_form:664-0'
    # pins (read-only)
    pins = {'v2_manifest': sha(V2 / 'overlay-manifest.json') == V2_MANIFEST_SHA,
            'v2_table': sha(V2 / 'W16-behavior-table.json') == V2_TABLE_SHA,
            'w12_02': sha(W12 / 'mods/w12-sv-pokemon-02/overlay-manifest.json') == W12_02_MANIFEST_SHA}
    if not all(pins.values()):
        raise SystemExit(f'pin mismatch: {pins}')
    print(json.dumps({'self_test': 'ok', 'pins': pins}))


if __name__ == '__main__':
    if '--forms' in sys.argv:
        from DF_forms_behaviour import run
        run('stage' in sys.argv)
    elif '--self-test' in sys.argv:
        self_test()
    elif '--check' in sys.argv:
        run(False)
    elif [a for a in sys.argv[1:] if a != '--compass'] == ['stage']:
        run(True)
    else:
        raise SystemExit(__doc__)
