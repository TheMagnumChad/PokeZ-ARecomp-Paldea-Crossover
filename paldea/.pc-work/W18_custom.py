"""W18: Chad's six custom Pokemon into the W12 SV Pokemon mod (private test build).

Designs: ../W18-CUSTOM-POKEMON.json. Sources (private D:, never in Git):
  private/w18-paradox-fakemon/src-*/.../romfs/pokemon/data/<pm>/<stem>   the six model mods (mesh/skeleton/textures)
  private/w18-paradox-fakemon/sv-base/pokemon/data/...                    Violet Raichu/Venusaur/Avalugg (W18_extract.py)
  private/w12/sv-root/pokemon/data/...                                     Violet Smeargle/Snorlax/Flygon (W12_materialize)
Per Pokemon:
  * guest folder = the complete Violet base folder (animations, eyes, locators) with the mod's files laid over it,
    every name renamed (same length) to the target stem, then the toolkit's own port_model onto the matching
    Z-A host's animation system (the same skeleton for every one of them: each mod reuses its base skeleton);
  * new_species (the three paradoxes): an unused Z-A slot (883/882/881; neither game has those species), so
    every native species lookup sees a valid species, like W12_remap. Own row (types, Protosynthesis, stats,
    genderless, Undiscovered egg group, moves), resource entry, size/movement rows from the host, alpha move,
    cry, names in all 11 languages;
  * variant_form (Decorator Smeargle, Mosslax): form 1 rows of the species (the Mega Delibird test proved Z-A
    accepts an added personal form row), own model; Smeargle keeps Smeargle's data, Mosslax gets Normal/Grass
    and a Grass move pool;
  * mega_form (Mega Flygon): form 1 row flagged Mega (species word +16 bit 8, as stock megas), own model,
    mega aura in the size row. The stone/megaevo/shop/item text is W18_mega.py.
Writes private/w18-paradox-fakemon/custom-report-01.json and private/w12/species-custom-01.json (read by
W16_behavior, W17_dex, W12_icons). Run with W12_env.PYTHON after W12_port.py / W12_remap.py (reruns of those
rebuild the mod, so rerun this after them). Usage: W18_custom.py [--only key,key]
"""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
import W12_port as P  # noqa: E402
import W12_remap as R  # noqa: E402

zm, pm = P.zm, P.pm
import za_formats as zf  # noqa: E402

W18_INPUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w18-paradox-fakemon')
W18 = P.SOURCE.workspace(W18_INPUT)
DESIGN = Path(__file__).resolve().parent.parent / 'W18-CUSTOM-POKEMON.json'
GUEST = W18 / 'guest' / 'pokemon'
CUSTOM = P.PRIVATE / 'species-custom-01.json'
REPORT = W18 / 'custom-report-01.json'
SRC = {'pm0026_00_00': 'src-raichu', 'pm0003_00_00': 'src-venusaur', 'pm0751_00_00': 'src-blastoise',
       'pm0235_00_00': 'src-smeargle', 'pm0143_00_00': 'src-snorlax', 'pm0330_00_00': 'src-flygon'}
STAT_KEYS = ('v0', 'v1', 'v2', 'v3', 'v4', 'v5')
EV_KEYS = {'hp': 'v0', 'atk': 'v1', 'def': 'v2', 'spa': 'v3', 'spd': 'v4', 'spe': 'v5'}
UNDISCOVERED = 15
MEGA_AURA = 'ik_effect/data/shader/poke/megashader/mega_preset01.trmtr'


def mod_folder(stem):
    hits = list((W18_INPUT / SRC[stem]).glob('*/Processed by Trinity Loader/romfs/pokemon/data/%s/%s' % (stem[:6], stem)))
    if len(hits) != 1:
        raise RuntimeError('model mod folder for %s: %s' % (stem, hits))
    return hits[0]


def base_folder(stem):
    for root in (W18 / 'sv-base' / 'pokemon' / 'data', Path(P.SV) / 'data'):
        p = root / stem[:6] / stem
        if p.is_dir():
            return p
    raise RuntimeError(f'No {P.SOURCE.edition} base folder for {stem}')


def build_guest(base_stem, new_stem):
    """Violet base folder + the mod's files, renamed to new_stem (same length, so flatbuffer strings stay valid)."""
    assert len(base_stem) == len(new_stem)
    out = GUEST / 'data' / new_stem[:6] / new_stem
    if out.exists():
        shutil.rmtree(out)
    old_b, new_b = base_stem.encode(), new_stem.encode()
    old_dir, new_dir = (base_stem[:6] + '/').encode(), (new_stem[:6] + '/').encode()
    laid = []
    for src_root, tag in ((base_folder(base_stem), 'base'), (mod_folder(base_stem), 'mod')):
        for dp, _, fn in os.walk(src_root):
            for f in fn:
                if f == 'desktop.ini':
                    continue
                rel = os.path.relpath(os.path.join(dp, f), src_root).replace(os.sep, '/')
                dst = out / rel.replace(base_stem, new_stem)
                dst.parent.mkdir(parents=True, exist_ok=True)
                data = Path(dp, f).read_bytes().replace(old_b, new_b).replace(old_dir, new_dir)
                dst.write_bytes(data)
                if tag == 'mod':
                    laid.append(rel)
    return str(GUEST), laid


def w12_host(species):
    rep = json.loads(P.REPORT.read_text(encoding='utf-8'))
    return rep[str(species)]['host']['folder']


def species_of_folder(folder):
    cat, _ = pm.load(P.ROOT, None, pm.CATALOG)
    for e in cat['table']:
        if e['model_path'].split('/')[1] == folder:
            return e['species_info'].get('species')
    raise RuntimeError('no Z-A species uses ' + folder)


def learn(entries):
    return [{'move': m, 'level': lv, 'f2': 10 if lv <= 1 else min(100, lv + 3)} for m, lv in entries]


def rows_by(mod):
    za, sch = pm.load(P.ROOT, mod, pm.PERSONAL)
    return za, sch, {(r['species']['species_index'], r['species']['species_form']): i for i, r in enumerate(za['entries'])}


def set_types_stats(row, d, types):
    if 'types' in d:
        row['f3'], row['f4'] = (types[t] for t in d['types'])
    if 'abilities' in d:
        row['f5'], row['f6'], row['f7'] = d['abilities']
    if 'stats' in d:
        row['f20'] = dict(zip(STAT_KEYS, d['stats']))


def catalog_entry(mod, species, form, stem, from_entry, mega=False):
    cat, csch = pm.load(P.ROOT, mod, pm.CATALOG)
    e = json.loads(json.dumps(from_entry))
    old = e['model_path'].split('/')[1]
    for k, v in list(e.items()):
        if isinstance(v, str):
            e[k] = v.replace(old[:6] + '/' + old, stem[:6] + '/' + stem).replace(old, stem)
    for k in ('animations', 'skeletons'):
        for item in e.get(k) or []:
            item['path'] = item['path'].replace(old[:6] + '/' + old, stem[:6] + '/' + stem).replace(old, stem)
            if mega:
                item['kind'] = 1
    e['defence_path'] = '%s/%s/%s_defence.hkx' % (stem[:6], stem, stem)
    e['species_info'] = {'species': species, **({'form': form} if form else {})}
    table = [r for r in cat['table'] if not (r['species_info'].get('species') == species
                                             and r['species_info'].get('form', 0) == form
                                             and not r['species_info'].get('gender'))]
    key = (species, form)
    at = next((i for i, r in enumerate(table)
               if (r['species_info'].get('species', 0), r['species_info'].get('form', 0)) > key), len(table))
    table.insert(at, e)
    cat['table'] = table
    pm.save(mod, pm.CATALOG, cat, csch)
    return e


def form_params(mod, species, form, mega=False):
    """Size and movement rows for an added form: the species' form-0 rows with the form set."""
    for rel, key, fkey in ((pm.MODEL_PARAM, 'devId', 'formId'), (pm.MOVE_PARAM, 'devNo', 'formNo')):
        d, sch = pm.load(P.ROOT, mod, rel)
        groups = d['values']
        groups[:] = [g for g in groups if not (g['root'][0].get(key) == species and g['root'][0].get(fkey, 0) == form)]
        src = next(g for g in groups if g['root'][0].get(key) == species and not g['root'][0].get(fkey)
                   and not g['root'][0].get('sex'))
        g = json.loads(json.dumps(src))
        g['root'] = [g['root'][0]]
        g['root'][0][fkey] = form
        if mega and key == 'devId':
            g['root'][0]['megaEvoAuraFile'] = MEGA_AURA
        i = groups.index(src) + 1
        groups.insert(i, g)
        pm.save(mod, rel, d, sch)


def alpha_form(mod, species, form, move):
    d, sch = pm.load(P.ROOT, mod, pm.OYABUN)
    row = next(r for r in d['root'] if r.get('devNo') == species)
    lst = [x for x in row.get('formTableList') or [] if x.get('formNo', 0) != form]
    base = next((x.get('wazaNo') for x in lst if not x.get('formNo')), None)
    lst.append({'formNo': form, 'wazaNo': move or base})
    row['formTableList'] = lst
    pm.save(mod, pm.OYABUN, d, sch)
    return move or base


def alpha_species(mod, slot, host_species, move):
    d, sch = pm.load(P.ROOT, mod, pm.OYABUN)
    d['root'] = [r for r in d['root'] if r.get('devNo') != slot]
    src = next(r for r in d['root'] if r.get('devNo') == host_species)
    r = json.loads(json.dumps(src))
    r['devNo'] = slot
    r['formTableList'] = [{'wazaNo': move}]
    d['root'].append(r)
    pm.save(mod, pm.OYABUN, d, sch)


def set_names(mod, names):
    """{slot: text} into monsname for all 11 languages (custom names have no translations yet)."""
    for lang in R.LANGS:
        rel = 'ik_message/dat/%s/common/monsname.dat' % lang
        src = mod.path_for(rel) if os.path.isfile(mod.path_for(rel)) else pm._game(P.ROOT, rel)
        if not os.path.isfile(src):
            continue
        template = open(src, 'rb').read()
        texts = list(zf.decode_msg(template))
        for slot, name in names.items():
            texts[slot] = name
        data = zm.encode_msg(texts, template)
        if [zf.decode_msg(data)[s] for s in names] != [names[s] for s in names]:
            raise RuntimeError(lang + ' names did not survive encoding')
        mod.add_bytes(rel, data)


def build_one(mod, d, types, usable, move_names):
    rep = {'key': d['key'], 'kind': d['kind']}
    if d['kind'] == 'new_species':
        species, form, stem = d['slot'], 0, 'pm%04d_00_00' % d['slot']
        host_folder, host_species = d['host_folder'], d['host_species']
    else:
        species, form, stem = d['species'], d['form'], d['stem']
        host_folder = w12_host(species)
        host_species = species_of_folder(host_folder)
    rep.update(species=species, form=form, stem=stem, host=host_folder)
    sv_root, laid = build_guest(d['base_stem'], stem)
    rep['mod_files_laid'] = len(laid)
    port = pm.port_model(P.ROOT, sv_root, mod, species, host_folder, sv_folder=stem, log=lambda m: None)
    rep['stand_in_animations'] = len(port['stand_ins'])
    rep['ragdoll'] = port.get('ragdoll')
    za, sch, at = rows_by(mod)
    if d['kind'] == 'new_species':
        base = za['entries'][at[(d['row_from'], 0)]]
        slot_row = za['entries'][at[(species, 0)]]
        row = json.loads(json.dumps(base))
        sp = dict(slot_row['species'])
        sp.update(species_index=species, species_form=0, f2=species, f3=base['species']['f3'],
                  height=next(r['species']['height'] for r in za['entries']
                              if r['species']['species_index'] == host_species and r['species']['species_form'] == 0),
                  weight=d['weight'])
        row['species'] = sp
        if 'f2' in slot_row:
            row['f2'] = slot_row['f2']
        else:
            row.pop('f2', None)
        set_types_stats(row, d, types)
        row['f9'] = d['catch_rate']
        row['f10'] = {'v0': 3, 'v1': 0}                     # genderless (as Rotom)
        row['f11'] = row['f12'] = UNDISCOVERED
        row['f13'] = {'v0': species, 'v1': 0, 'v2': 0, 'v3': 0}
        row['f19'] = {k: 0 for k in STAT_KEYS}
        for k, v in d['ev'].items():
            row['f19'][EV_KEYS[k]] = v
        row['is_present'] = True
        own = learn(d['learnset'])
        have = {m['move'] for m in own}
        keep = [m for m in base.get('learnset') or [] if m['move'] not in have and m.get('level', 0) < 250]
        row['learnset'] = sorted([m for m in own + keep if m['move'] in usable], key=lambda m: m['level'])
        row['technical_machines'] = sorted({m for m in (base.get('technical_machines') or []) + d['tms'] if m in usable})
        row['reminder_moves'] = [m for m in base.get('reminder_moves') or [] if m in usable]
        row['egg_moves'], row['evo_table'] = [], []
        za['entries'][at[(species, 0)]] = row
        pm.save(mod, pm.PERSONAL, za, sch)
        sv_entry = next(e for e in pm.sv_catalog(P.SV) if e['model_path'].split('/')[1] == d['base_stem']) \
            if any(e['model_path'].split('/')[1] == d['base_stem'] for e in pm.sv_catalog(P.SV)) else None
        if sv_entry is None:
            cat, _ = pm.load(P.ROOT, mod, pm.CATALOG)
            sv_entry = next(e for e in cat['table'] if e['model_path'].split('/')[1] == d['base_stem'])
        catalog_entry(mod, species, 0, stem, sv_entry)
        pm.add_params(P.ROOT, mod, species, host_species, row['species']['height'])
        if d['alpha_move'] in usable:
            alpha_species(mod, species, host_species, d['alpha_move'])
            rep['alpha_move'] = move_names[d['alpha_move']]
        else:                       # not a Z-A move: the toolkit's pick (strongest usable level-up move)
            best = pm.add_alpha_move(P.ROOT, mod, species, host_species)
            rep['alpha_move'] = '%s (designed %s is not a Z-A move)' % (move_names.get(best, best), move_names[d['alpha_move']])
        rep['cry'] = pm.add_cry(P.ROOT, mod, species, d['cry_from'])
    else:
        base = za['entries'][at[(species, 0)]]
        row = json.loads(json.dumps(base))
        row['species'] = dict(base['species'], species_form=form)
        if d['kind'] == 'mega_form':
            row['species']['f8'] = row['species'].get('f8', 0) | 8
            row['evo_table'] = []
        set_types_stats(row, d, types)
        if 'learnset_replace' in d:
            row['learnset'] = [m for m in learn(d['learnset_replace']) if m['move'] in usable]
        if 'tms_add' in d:
            row['technical_machines'] = sorted({m for m in (row.get('technical_machines') or []) + d['tms_add'] if m in usable})
        if (species, form) in at:
            za['entries'][at[(species, form)]] = row
        else:
            za['entries'].insert(at[(species, 0)] + 1, row)
        pm.save(mod, pm.PERSONAL, za, sch)
        cat, _ = pm.load(P.ROOT, mod, pm.CATALOG)
        base_entry = next(e for e in cat['table'] if e['species_info'].get('species') == species
                          and not e['species_info'].get('form') and not e['species_info'].get('gender'))
        catalog_entry(mod, species, form, stem, base_entry, mega=d['kind'] == 'mega_form')
        form_params(mod, species, form, mega=d['kind'] == 'mega_form')
        am = d.get('alpha_move')
        rep['alpha_move'] = alpha_form(mod, species, form, am if am in usable else None)
    # the toolkit's own completeness check (row, resource entry, files, shaders, size/movement, alpha, cry)
    rep['check'] = pm.check(P.ROOT, mod, species) if form == 0 else 'form: see form_check'
    if form:
        za, _, at = rows_by(mod)
        cat, _ = pm.load(P.ROOT, mod, pm.CATALOG)
        rep['form_check'] = {'row': (species, form) in at,
                             'catalog': any(e['species_info'].get('species') == species and e['species_info'].get('form') == form
                                            for e in cat['table']),
                             'model_folder': os.path.isdir(mod.path_for('ik_pokemon/data/%s/%s' % (stem[:6], stem)))}
    rep['dropped_moves'] = sorted({move_names.get(m, m) for m, _ in d.get('learnset', []) + d.get('learnset_replace', [])
                                   if m not in usable})
    rep['ok'] = (all(ok for ok, t in rep['check'] if not t.startswith('icons')) if form == 0
                 else all(rep['form_check'].values()))
    return rep


def main(argv):
    design = json.loads(DESIGN.read_text(encoding='utf-8'))
    only = set(argv[argv.index('--only') + 1].split(',')) if '--only' in argv else None
    types = design['types']
    names_en = json.loads((W18 / 'sv-names-en.json').read_text(encoding='utf-8'))
    move_names = dict(enumerate(names_en['wazaname']))
    usable, _ = pm.usable_moves(P.ROOT)
    mod = zm.Mod(str(P.MOD_DIR))
    report = json.loads(REPORT.read_text(encoding='utf-8')) if REPORT.exists() else {}
    for d in design['species']:
        if only and d['key'] not in only:
            continue
        try:
            rep = build_one(mod, d, types, usable, move_names)
        except Exception as error:  # noqa: BLE001
            import traceback
            rep = {'key': d['key'], 'ok': False, 'error': '%s: %s' % (type(error).__name__, error),
                   'trace': traceback.format_exc(limit=4)[-1200:]}
        report[d['key']] = rep
        print('%-20s %s %s' % (d['key'], 'ok' if rep.get('ok') else 'ERR', rep.get('error', '')[:200]), flush=True)
    set_names(mod, {d['slot']: d['name'] for d in design['species'] if d['kind'] == 'new_species'
                    and report.get(d['key'], {}).get('ok')})
    from W18_textures import stage
    stage(P.MOD_DIR / 'romfs')
    REPORT.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding='utf-8')
    custom = {'about': 'W18 custom Pokemon (W18_custom.py): new species slots and added forms in w12-sv-pokemon',
              'species': {str(d['slot']): {'key': d['key'], 'name': d['name'], 'stem': 'pm%04d_00_00' % d['slot'],
                                           'behavior_from': '%d-0' % d['host_species'], 'host': d['host_folder'],
                                           'category': d['category'], 'dex': d['dex'], 'weight': d['weight']}
                          for d in design['species'] if d['kind'] == 'new_species'},
              'forms': {'%d-%d' % (d['species'], d['form']): {'key': d['key'], 'form_name': d['form_name'],
                                                               'stem': d['stem'], 'kind': d['kind'],
                                                               'behavior_from': '%d-0' % d['species'], 'dex': d['dex'],
                                                               'spawn_share': d.get('spawn_share')}
                        for d in design['species'] if d['kind'] != 'new_species'},
              'status': {k: v.get('ok') for k, v in report.items()}}
    CUSTOM.write_text(json.dumps(custom, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({'ok': sum(1 for v in report.values() if v.get('ok')), 'of': len(report), 'report': str(REPORT)}))


if __name__ == '__main__':
    main(sys.argv)
