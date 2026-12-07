"""Opening gifts read from the owned SV source for the W19 item layer."""

from pathlib import Path

import BI_items as bi
import W19_items as w19
from W17_msg import Msg, read_dat, read_tbl, write_dat, write_tbl

GIFTS = {
    1830: 'ITEMID_SANDOUICCHI',
    1831: 'ITEMID_DENSETSUBOORUA',
    1832: 'ITEMID_DENSETSUBOORUB',
}
DONOR = 1278  # Rotom Catalog: native key pocket, key category, and 999 cap.
SV_LANG = {'LATAM': 'Spanish'}


def item_rows(sv_rows, sv_symbols, stock, occupied):
    if GIFTS.keys() & occupied:
        raise ValueError('An opening gift ID is already in use')
    pocket, category, cap = (bi.scalar(stock[DONOR], i) for i in (1, 5, 6))
    if (pocket, category, cap) != (0, 4, 999):
        raise ValueError('Native key-item donor changed')
    rows = {}
    for key, symbol in GIFTS.items():
        source = sv_rows[key]
        metadata = tuple(source[k] for k in ('FieldPocket', 'ItemType', 'FieldFunctionType', 'SlotMaxNum'))
        if sv_symbols[key] != symbol or metadata != (8, 9, 0, cap) or source['Price'] != 0:
            raise ValueError(f'SV opening gift {key} changed')
        rows[str(key)] = dict(sv_item=key, za_item=key, family='story_key', state='staged',
                              donor=DONOR, pocket=pocket, category=category, max_count=cap,
                              price=source['Price'], sort=source['SortNum'], dev_name=symbol,
                              icon=f'item_{key:04d}', sv_icon=source['IconName'])
    return rows


def label(bank, item):
    kind = 'ITEMINFO' if bank == 'iteminfo' else 'ITEMNAME'
    return f'{kind}_{item:03d}'


def merge_bank(base, bank, source, stock, slots=GIFTS, *, source_slots=None):
    dest = Msg(*base)
    for item in slots:
        key = label(bank, item)
        line = source.get(label(bank, source_slots[item]) if source_slots is not None else key)
        prior = dest.get(key)
        if line is None or not bi.is_named(line):
            raise ValueError(f'Missing SV opening gift text {bank}/{key}')
        if prior not in (None, line, stock.get(key)):
            raise ValueError(f'Opening gift text would replace an active label {bank}/{key}')
        if prior is None:
            dest.index[key] = len(dest.labels)
            dest.labels.append(key)
            dest.lines.append(line)
        else:
            dest.lines[dest.index[key]] = line
    pair = write_dat(dest.lines), write_tbl(dest.labels_with_max())
    if read_dat(pair[0]) != dest.lines or read_tbl(pair[1]) != dest.labels_with_max():
        raise ValueError(f'Opening gift text failed readback in {bank}')
    return pair


def presentation(za, sv, launcher, base, rows, overrides, *, source_slots=None):
    from IF_recipe_picker import rename_icon

    target = {(lang, bank): w19.message_stem(lang, bank)
              for lang in w19.LANGUAGES for bank in w19.BANKS}
    source = {(lang, bank): w19.message_stem(SV_LANG.get(lang, lang), bank, 'message')
              for lang, bank in target}
    extensions = ('.dat', '.tbl')
    icon_paths = {key: w19.icon_path(row['sv_icon'], 'appli') for key, row in rows.items()}
    paths = {stem + ext for stem in source.values() for ext in extensions} | set(icon_paths.values())
    sv_files = bi.read_members(sv.romfs, sorted(paths), launcher=launcher)
    stock, za_files = w19.read_base(za, [stem + ext for stem in target.values() for ext in extensions],
                                    launcher, base, optional_base=True)
    files = {}
    for key, stem in target.items():
        paths = [stem + ext for ext in extensions]
        original = Msg(*(sv_files[source[key] + ext] for ext in extensions))
        pair = merge_bank([overrides.get(path, za_files[path]) for path in paths], key[1], original,
                          Msg(*(stock[path] for path in paths)),
                          slots=GIFTS if source_slots is None else source_slots, source_slots=source_slots)
        files.update(zip(paths, pair, strict=True))
    for key, row in rows.items():
        path = icon_paths[key]
        files[w19.icon_path(row['icon'])] = rename_icon(sv_files[path], Path(path).stem, row['icon'])
    return files, w19.inventory(za_files), w19.inventory(sv_files)
