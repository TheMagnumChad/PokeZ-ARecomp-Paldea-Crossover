"""W17 (Pokédex conversion): build the Z-A Pokédex overlay for every Scarlet/Violet species.

What Z-A's Pokédex reads (mapped in W17_pokedex.md):
  * text by label, built natively with the format strings ZKN_COMMENT_A_%03d_%03d, ZKN_TYPE_%03d,
    ZKN_TYPE_%03d_%03d, ZKN_HEIGHT_%03d_%03d, ZKN_WEIGHT_%03d_%03d, ZKN_FORM_%03d_%03d (main image strings),
    from ik_message/dat/<lang>/common/{zukan_comment_A,zkn_type,zkn_height,zkn_weight,zkn_form}. Z-A
    stripped the entries of species it does not use: their lines remain as [VAR BDFF(n)] placeholders
    under hashed labels, so the native lookup finds nothing for them;
  * membership and section from world/exl/pokedex_contents_data (order, species, dex 0 Lumiose / 1 Hyperspace);
  * the displayed number from personal_array slot 2 (u16) of the species row;
  * height and weight numbers from the personal species struct (already equal to Violet's for every
    shared key, checked here).

This script (no game, no lock, no saves, nothing outside private/w17):
  1. fills every missing Z-A label from Violet for every Violet-present species/form, in all 11 Z-A
     languages (LATAM from Violet Spanish). Entries come from Violet's own entry (zukan_comment_B) by
     default, or Scarlet's (zukan_comment_A) with --scarlet. Z-A's own text is never replaced, except
     for the unused Z-A slots W12 gives to species numbered past 1010 (private/w12/species-remap-01.json),
     whose labels take that Violet species' text;
  2. adds the three SV region titles to pokedex.dat (pokedex_30_03..05) for a later region switch;
  3. writes the regional crosswalk (Paldea 1-400, Kitakami 1-200, Blueberry 1-243, Z-A section and
     number, slot) and the append order for species Z-A's lists lack (dex-plan-01.json);
  4. stages the text files as mod w17-sv-pokedex with a manifest. The contents list and the personal
     numbers depend on which species are playable, so W17_mount.py builds them at mount time.
Usage: W17_dex.py [--scarlet | --violet | --edition <e> | --config <cfg> --launcher-root <dir>]
  (W17_edition.py: Violet writes overlay/ + dex-plan-01.json as before; Scarlet writes overlay-scarlet/ +
  dex-plan-01-scarlet.json, so a Scarlet run never replaces the pinned Violet overlay f4258bc3...)
"""
from collections import defaultdict
from hashlib import md5, sha256
import json
from pathlib import Path
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W17_flat import root  # noqa: E402
from W17_msg import Msg, text, write_dat, write_tbl  # noqa: E402
import W17_edition  # noqa: E402
from sv_source import fixture_or_selected

# When run as a script the command line picks the edition (and exports W17_EDITION); importers use the env.
EDITION = W17_edition.resolve(sys.argv[1:]) if __name__ == '__main__' else W17_edition.from_env()

PRIVATE = Path(r'D:\Games\Paldea\pc-agent-20261114\private')
SV_SOURCE = fixture_or_selected()
W17_BASE = PRIVATE / 'w17'
W17 = SV_SOURCE.workspace(W17_BASE)
ZA_FILES = W17_BASE / 'za/files'
SV_FILES = SV_SOURCE.cache(W17_BASE, 'violet') / 'files'
W12 = SV_SOURCE.workspace(PRIVATE / 'w12')
REMAP = W12 / 'species-remap-01.json'
MOD = 'w17-sv-pokedex'
OVERLAY = W17 / ('overlay' + W17_edition.suffix(EDITION))
PLAN = W17 / f'dex-plan-01{W17_edition.suffix(EDITION)}.json'
MOD_ROOT = OVERLAY / 'mods' / MOD / 'romfs'
ZA_LANGS = ['English', 'French', 'German', 'Italian', 'JPN', 'JPN_KANJI', 'Korean', 'LATAM', 'Simp_Chinese',
            'Spanish', 'Trad_Chinese']
SV_LANG = {lang: ('Spanish' if lang == 'LATAM' else lang) for lang in ZA_LANGS}
# Z-A file -> (Violet file, Violet label prefix, Z-A label prefix)
FILES = {'zukan_comment_A': ('zukan_comment_B', 'ZKN_COMMENT_B_', 'ZKN_COMMENT_A_'),
         'zkn_type': ('zkn_type', 'ZKN_TYPE_', 'ZKN_TYPE_'),
         'zkn_height': ('zkn_height', 'ZKN_HEIGHT_', 'ZKN_HEIGHT_'),
         'zkn_weight': ('zkn_weight', 'ZKN_WEIGHT_', 'ZKN_WEIGHT_'),
         'zkn_form': ('zkn_form', 'ZKN_FORM_', 'ZKN_FORM_')}
REGIONS = (('paldea', 2, 400), ('kitakami', 3, 200), ('blueberry', 4, 243))
TITLES = {'pokedex_30_03': ('Paldea Pokédex', 'pokedex_00_01'), 'pokedex_30_04': (None, 'pokedex_16_00'),
          'pokedex_30_05': (None, 'pokedex_19_00')}
KEY = re.compile(r'^(?P<prefix>[A-Z_]+?_)(?P<dev>\d{3,4})(?:_(?P<form>\d{3}))?$')


def msg(base, root_dir, lang, name):
    folder = base / root_dir / 'dat' / lang / 'common'
    dat, tbl = folder / f'{name}.dat', folder / f'{name}.tbl'
    if not dat.exists():
        return None, None, None
    raw_dat, raw_tbl = dat.read_bytes(), tbl.read_bytes() if tbl.exists() else None
    m = Msg(raw_dat, raw_tbl)
    if not m.roundtrip_ok(raw_dat, raw_tbl):
        raise ValueError(f'{lang}/{name}: message file does not round-trip')
    return m, raw_dat, raw_tbl


def personal(path):
    rows = root(path.read_bytes()).vector_tables(0)
    out = {}
    for r in rows:
        s = r.struct(0, 'HHHHHH')
        out[(s[0], s[1])] = {'national': s[2], 'height': s[4], 'weight': s[5], 'present': bool(r.scalar(1, 'B')),
                             'slots': {slot: r.scalar(slot, 'H') for slot in (2, 3, 4)}}
    return out


def placeholder(units):
    """True for Z-A's stripped line: only a [VAR BDFF(n)] tag."""
    return len(units) >= 3 and units[0] == 0x10 and units[2] == 0xBDFF and all(u == 0 for u in units[2 + units[1]:])


def label_key(label):
    m = KEY.match(label)
    return None if not m or label.startswith('msg_') else (int(m['dev']), int(m['form'] or 0))


def stripped_identity(zm):
    """{original label: line index} for Z-A's stripped lines.

    Z-A kept each stripped line in its original position under the label msg_<MD5 of the original
    label>, so a candidate label is matched exactly by hashing it (checked: line 901 of zukan_comment_A
    is msg_fbfb94ef... = MD5("ZKN_COMMENT_A_906_000"), Sprigatito).
    """
    return {label: i for i, label in enumerate(zm.labels)
            if label.startswith('msg_') and placeholder(zm.lines[i][0])}


def hole_for(holes, label):
    return holes.get('msg_' + md5(label.encode('utf-8')).hexdigest())


def load_remap():
    if not REMAP.exists():
        return {}, False
    data = json.loads(REMAP.read_text(encoding='utf-8'))
    return {int(k): int(v) for k, v in data['map'].items()}, True


CUSTOM = W12 / 'species-custom-01.json'   # W18 custom species slots and added forms


def load_custom():
    return json.loads(CUSTOM.read_text(encoding='utf-8')) if CUSTOM.exists() else {'species': {}, 'forms': {}}


def _units(value):
    return tuple(ord(c) for c in value) + (0,)          # '\n' is 0x0A, the game's line break


def _imperial(height_cm, weight_hg):
    inches = round(height_cm / 2.54)
    return "%d'%02d\"" % (inches // 12, inches % 12), '%.1f lbs.' % (weight_hg / 10 * 2.20462)


def custom_lines(custom, za_name, za_rows):
    """{label: text} for W18's custom Pokemon (English text in every language until translated)."""
    out = {}
    for slot, c in custom.get('species', {}).items():
        slot = int(slot)
        out.update({'zukan_comment_A': {'ZKN_COMMENT_A_%03d_000' % slot: c['dex']},
                    'zkn_type': {'ZKN_TYPE_%03d' % slot: c['category']},
                    'zkn_form': {'ZKN_FORM_%03d_000' % slot: ''}}.get(za_name, {}))
    for key, c in custom.get('forms', {}).items():
        sp, form = (int(x) for x in key.split('-'))
        out.update({'zukan_comment_A': {'ZKN_COMMENT_A_%03d_%03d' % (sp, form): c['dex']},
                    'zkn_form': {'ZKN_FORM_%03d_%03d' % (sp, form): c['form_name']}}.get(za_name, {}))
    return out


def place(lines, labels, index, holes, target, line):
    if target in index:
        lines[index[target]] = line
    else:
        at = hole_for(holes, target)
        if at is not None:
            lines[at], labels[at] = line, target
            index[target] = at
        else:
            index[target] = len(lines)
            lines.append(line)
            labels.append(target)


def regional(sv, za_rows):
    """Crosswalk of every SV regional Dex number, Z-A section and number."""
    contents = root((ZA_FILES / 'world/exl/pokedex_contents_data/pokedex_contents_data/pokedex_contents_data.bin')
                    .read_bytes()).vector_tables(0)
    za_member = {}
    for e in contents:
        order, dev, section = (e.scalar(i, 'i') for i in range(3))
        za_member[dev] = {'section': ('lumiose', 'hyperspace')[section], 'order': order,
                          'number': za_rows[(dev, 0)]['slots'][2]}
    species = defaultdict(dict)
    for region, slot, limit in REGIONS:
        numbers, forms = defaultdict(set), defaultdict(list)
        for (dev, form), row in sv.items():
            if row['present'] and row['slots'][slot]:
                numbers[row['slots'][slot]].add(dev)
                forms[dev].append(form)
        if sorted(numbers) != list(range(1, limit + 1)) or any(len(v) != 1 for v in numbers.values()):
            raise ValueError(f'{region}: regional numbering changed')
        for number, devs in numbers.items():
            dev = next(iter(devs))
            species[dev][region] = number
            species[dev].setdefault('numbered_forms', {})[region] = sorted(forms[dev])
    return species, za_member


def build(source=EDITION):
    if source != EDITION:
        raise ValueError(f'build({source!r}) needs W17_EDITION={source} (outputs are per edition)')
    remap, remap_ready = load_remap()
    custom = load_custom()
    sv = personal(SV_FILES / 'avalon/data/personal_array.bin')
    za = personal(ZA_FILES / 'avalon/data/personal_array.bin')
    size_mismatch = [k for k in sv.keys() & za.keys() if (sv[k]['height'], sv[k]['weight']) != (za[k]['height'], za[k]['weight'])]
    if size_mismatch:
        raise ValueError(f'height/weight differ for {size_mismatch[:5]}')
    sv_present = {k for k, r in sv.items() if r['present']}
    sv_devs = {d for d, _ in sv_present}
    slot_of = lambda dev: remap.get(dev, dev)  # noqa: E731
    override_slots = {slot_of(d) for d in remap}

    if MOD_ROOT.exists():
        shutil.rmtree(MOD_ROOT.parent)
    files, stats = [], defaultdict(dict)
    for lang in ZA_LANGS:
        for za_name, (sv_name, sv_prefix, za_prefix) in FILES.items():
            if source == 'scarlet' and za_name == 'zukan_comment_A':
                sv_name, sv_prefix = 'zukan_comment_A', 'ZKN_COMMENT_A_'
            zm, _, _ = msg(ZA_FILES, 'ik_message', lang, za_name)
            vm, _, _ = msg(SV_FILES, 'message', SV_LANG[lang], sv_name)
            lines, labels = list(zm.lines), list(zm.labels)
            index = dict(zm.index)
            holes = stripped_identity(zm)
            added = replaced = filled = 0
            for vlabel, vline in zip(vm.labels, vm.lines):
                m = KEY.match(vlabel)
                if not m or m['prefix'] != sv_prefix:
                    continue
                dev = int(m['dev'])
                if dev not in sv_devs or placeholder(vline[0]):
                    continue
                form = m['form']
                if form is not None and form != '999' and (dev, int(form)) not in sv_present:
                    continue
                slot = slot_of(dev)
                target = za_prefix + ('%03d' % slot) + ('' if form is None else '_' + form)
                if target in index:
                    if slot not in override_slots or dev not in remap:
                        continue
                    lines[index[target]] = vline
                    replaced += 1
                    continue
                at = hole_for(holes, target)
                if at is not None:          # Z-A's own stripped line for this key: fill it in place
                    lines[at], labels[at] = vline, target
                    index[target] = at
                    filled += 1
                    continue
                index[target] = len(lines)
                lines.append(vline)
                labels.append(target)
                added += 1
            custom_set = custom_lines(custom, za_name, za)
            for target, value in custom_set.items():
                place(lines, labels, index, holes, target, (_units(value), 0))
            if za_name in ('zkn_height', 'zkn_weight'):
                # custom species: the host model's line in this language (same height; weight number swapped,
                # keeping the language's own units and decimal mark)
                for slot, c in custom.get('species', {}).items():
                    host = int(c['behavior_from'].split('-')[0])
                    src = '%s%03d_000' % (za_prefix, host)
                    if src not in index:
                        continue
                    line = lines[index[src]]
                    if za_name == 'zkn_weight':
                        old_text = ''.join(chr(u) for u in line[0] if u)
                        kg = c['weight'] / 10
                        def swap(m, kg=kg):
                            sep = ',' if ',' in m.group(0) else '.'
                            value = kg * 2.20462 if 'lbs' in old_text else kg
                            return ('%.1f' % value).replace('.', sep)
                        line = (_units(re.sub(r'\d+(?:[.,]\d+)?', swap, old_text, count=1)), line[1])
                    place(lines, labels, index, holes, '%s%03d_000' % (za_prefix, int(slot)), line)
                # added forms: the same size text as form 0
                for key in custom.get('forms', {}):
                    sp, form = (int(x) for x in key.split('-'))
                    src = '%s%03d_000' % (za_prefix, sp)
                    if src in index:
                        place(lines, labels, index, holes, '%s%03d_%03d' % (za_prefix, sp, form), lines[index[src]])
            stats[lang][za_name] = {'stock_lines': len(zm.lines), 'filled_in_place': filled, 'appended': added,
                                    'replaced_for_remap': replaced, 'custom': len(custom_set)}
            files.append((f'ik_message/dat/{lang}/common/{za_name}', write_dat(lines),
                          write_tbl(labels + [zm.max_label])))
        # region titles for a later region switch
        zm, _, _ = msg(ZA_FILES, 'ik_message', lang, 'pokedex')
        vm, _, _ = msg(SV_FILES, 'message', SV_LANG[lang], 'pokedex')
        lines, labels = list(zm.lines), list(zm.labels)
        for label, (english, source_label) in TITLES.items():
            if label in zm.index:
                raise ValueError(f'{label} already exists in Z-A')
            line = vm.get(source_label)
            if lang == 'English' and english:
                line = (tuple(ord(c) for c in english) + (0,), line[1] if line else 0)
            labels.append(label)
            lines.append(line)
        files.append((f'ik_message/dat/{lang}/common/pokedex', write_dat(lines), write_tbl(labels + [zm.max_label])))

    manifest = []
    for logical, dat, tbl in files:
        for ext, body in (('.dat', dat), ('.tbl', tbl)):
            dest = MOD_ROOT / (logical + ext)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
            manifest.append({'logical_path': logical + ext, 'relative_file': str(dest.relative_to(OVERLAY)).replace('\\', '/'),
                             'size': len(body), 'sha256': sha256(body).hexdigest()})

    species, za_member = regional(sv, za)
    names, _, _ = msg(SV_FILES, 'message', 'English', 'monsname')
    crosswalk, append = [], []
    for region, _, _ in REGIONS:
        for dev in sorted((d for d in species if region in species[d]), key=lambda d: species[d][region]):
            if dev not in za_member and dev not in append:
                append.append(dev)
    for dev in sorted(species):
        crosswalk.append({'dev': dev, 'slot': slot_of(dev), 'national': sv[(dev, 0)]['national'],
                          'name': names.text('MONSNAME_%03d' % dev), **species[dev],
                          'za': za_member.get(dev), 'za_row_present_stock': za.get((slot_of(dev), 0), {}).get('present', False),
                          'append_rank': append.index(dev) + 1 if dev in append else None})
    for slot, c in sorted(custom.get('species', {}).items(), key=lambda kv: int(kv[0])):
        slot = int(slot)
        crosswalk.append({'dev': slot, 'slot': slot, 'national': 0, 'name': c['name'], 'custom': c['key'],
                          'numbered_forms': {'custom': [0]}, 'za': None, 'za_row_present_stock': False,
                          'append_rank': len(append) + 1})
        append.append(slot)
    plan = {'about': 'W17 Pokédex plan: SV regional numbers, Z-A membership, append order (W17_dex.py)',
            'comment_source': source, 'remap_ready': remap_ready, 'remap': {str(k): v for k, v in remap.items()},
            'za_stock_members': len(za_member), 'za_stock_max_number': max(v['number'] for v in za_member.values()),
            'append_order_devs': append, 'species': crosswalk,
            'region_titles': {k: v[1] for k, v in TITLES.items()}}
    body = json.dumps(plan, ensure_ascii=False, indent=1).encode('utf-8')
    PLAN.write_bytes(body)
    overlay_manifest = {'mod': MOD, 'comment_source': source, 'remap_ready': remap_ready, 'files': manifest,
                        'plan_sha256': sha256(body).hexdigest(), 'stats': stats}
    if SV_SOURCE.game:
        overlay_manifest.update(text_image=SV_SOURCE.edition, sv_identity=SV_SOURCE.identity())
    elif source != 'violet':
        overlay_manifest['text_image'] = 'violet'
    (OVERLAY / 'overlay-manifest.json').write_text(json.dumps(overlay_manifest, indent=1), encoding='utf-8')
    check_entries(plan)
    return overlay_manifest, plan


def check_entries(plan):
    """Every regional species must have an entry in every language for at least one numbered form."""
    for lang in ZA_LANGS:
        folder = MOD_ROOT / 'ik_message' / 'dat' / lang / 'common'
        m = Msg((folder / 'zukan_comment_A.dat').read_bytes(), (folder / 'zukan_comment_A.tbl').read_bytes())
        for row in plan['species']:
            forms = {f for fs in row['numbered_forms'].values() for f in fs}
            if not any(m.get('ZKN_COMMENT_A_%03d_%03d' % (row['slot'], f)) and
                       not placeholder(m.get('ZKN_COMMENT_A_%03d_%03d' % (row['slot'], f))[0]) for f in forms):
                raise ValueError(f'{lang}: no entry for {row["name"]} ({row["dev"]})')


if __name__ == '__main__':
    om, plan = build(EDITION)
    en = om['stats']['English']
    print(json.dumps({'files': len(om['files']), 'english': en, 'remap_ready': om['remap_ready'],
                      'sv_regional_species': len(plan['species']), 'append': len(plan['append_order_devs']),
                      'za_members': plan['za_stock_members'], 'za_max_number': plan['za_stock_max_number']}, indent=1))
