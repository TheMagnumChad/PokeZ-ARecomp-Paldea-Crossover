"""UK: the three SV materials Nemona gives at Los Platos (common_0210 ADD_ITEM x10 each) as W19 item rows.

Claude child UK, 2026-12-02. Static only. SV itemdata_array (Violet 4.0.0, read-only):
  1960 ITEMID_SOZAI05  Mankey Fur   pocket 9 (materials) type 12, price 80, sort 5,   icon item_1956
  1995 ITEMID_SOZAI40  Ralts Dust   pocket 9, type 12, price 80, sort 40,  icon item_1956
  2159 ITEMID_SOZAI204 Wooper Slime pocket 9, type 12, price 60, sort 204, icon item_1956
They are not in W19's map (BI maps 515, TF adds 1830-1832). Z-A has the SV ids 1960/1995/2159 occupied and no materials pocket, so
the rows take the three bag slots IF's note leaves free above W19 (2997-2999; W19 fills 2690-2996, 3000-3007 are occupied),
pocket 3 (Treasures) / category 3 / cap 999 from donor 86 (Tiny Mushroom, W19's Herba Mystica donor, as IF's picker does).
Name/description banks (7 banks x 11 languages, LATAM from SV Spanish) and the SV icon (renamed per slot) follow TF_items.

Hook for W19 `assemble(opening=True)` (the W19/TF owner merges; this file edits neither):
    import UK_items as uk
    mats = uk.item_rows(sv_rows, sv_symbols, stock, occupied)          # beside tf.item_rows(...)
    rows.update(mats); ordered = sorted([*ordered, *gifts.values(), *mats.values()], key=...)
    files, banks, src = uk.presentation(za, sv, launcher, base, mats, presentation)   # beside tf.presentation(...)
The grant itself: UK_open.py UK_GRANTS=host emits `ITEMID_SOZAI05/40/204` x10 (command 25); TF_grant.c's gifts[] needs three
rows {"ITEMID_SOZAI05", 2997}, {"ITEMID_SOZAI40", 2998}, {"ITEMID_SOZAI204", 2999} (resolver buffer sizeof "ITEMID_SOZAI204").

usage: UK_items.py check   (reads SV, verifies the rows above, writes private/UK/items-01/UK_materials.json)
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import BI_items as bi  # noqa: E402
import TF_items as tf  # noqa: E402
import W19_items as w19  # noqa: E402
from W17_msg import Msg, write_dat, write_tbl  # noqa: E402

PRIVATE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\UK')
MATERIALS = {1960: ('ITEMID_SOZAI05', 2997, 'Mankey Fur', 80, 5), 1995: ('ITEMID_SOZAI40', 2998, 'Ralts Dust', 80, 40),
             2159: ('ITEMID_SOZAI204', 2999, 'Wooper Slime', 60, 204)}
SV_ICON = 'item_1956'
DONOR = 86
SV_LANG = tf.SV_LANG


def item_rows(sv_rows, sv_symbols, stock, occupied):
    taken = {slot for _, slot, *_ in MATERIALS.values()}
    if taken & (set(occupied) | set(stock)):
        raise ValueError('A UK material slot is already in use')
    pocket, category, cap = (bi.scalar(stock[DONOR], i) for i in (1, 5, 6))
    if (pocket, category, cap) != (3, 3, 999):
        raise ValueError('Treasure donor changed')
    rows = {}
    for sv, (symbol, slot, _, price, sort) in MATERIALS.items():
        source = sv_rows[sv]
        meta = (source['FieldPocket'], source['ItemType'], source['SlotMaxNum'], source['Price'], source['SortNum'],
                source['IconName'])
        if sv_symbols[sv] != symbol or meta != (9, 12, 999, price, sort, SV_ICON):
            raise ValueError(f'SV material {sv} changed: {meta}')
        rows[str(sv)] = dict(sv_item=sv, za_item=slot, family='material', state='staged', donor=DONOR, pocket=pocket,
                             category=category, max_count=cap, price=price, sort=sort, dev_name=symbol,
                             icon=f'item_{slot:04d}', sv_icon=SV_ICON)
    return rows


def label(bank, item):
    return f"{'ITEMINFO' if bank == 'iteminfo' else 'ITEMNAME'}_{item:03d}"


def merge_bank(base, bank, source, stock):
    """Same as TF_items.merge_bank, but the SV label (SV id) lands on the Z-A label (slot id)."""
    dest = Msg(*base)
    for sv, (_, slot, *_) in MATERIALS.items():
        line = source.get(label(bank, sv))
        key = label(bank, slot)
        prior = dest.get(key)
        if line is None or not bi.is_named(line):
            raise ValueError(f'Missing SV material text {bank}/{label(bank, sv)}')
        if prior not in (None, line, stock.get(key)):
            raise ValueError(f'Material text would replace an active label {bank}/{key}')
        if prior is None:
            dest.index[key] = len(dest.labels)
            dest.labels.append(key)
            dest.lines.append(line)
        else:
            dest.lines[dest.index[key]] = line
    pair = write_dat(dest.lines), write_tbl(dest.labels_with_max())
    return pair


def presentation(za, sv, launcher, base, rows, overrides):
    from IF_recipe_picker import rename_icon

    target = {(lang, bank): w19.message_stem(lang, bank) for lang in w19.LANGUAGES for bank in w19.BANKS}
    source = {(lang, bank): w19.message_stem(SV_LANG.get(lang, lang), bank, 'message') for lang, bank in target}
    ext = ('.dat', '.tbl')
    icon_paths = {key: w19.icon_path(row['sv_icon'], 'appli') for key, row in rows.items()}
    paths = {stem + e for stem in source.values() for e in ext} | set(icon_paths.values())
    sv_files = bi.read_members(sv.romfs, sorted(paths), launcher=launcher)
    stock, za_files = w19.read_base(za, [stem + e for stem in target.values() for e in ext], launcher, base,
                                    optional_base=True)
    files = {}
    for key, stem in target.items():
        pair_paths = [stem + e for e in ext]
        original = Msg(*(sv_files[source[key] + e] for e in ext))
        pair = merge_bank([overrides.get(p, za_files[p]) for p in pair_paths], key[1], original,
                          Msg(*(stock[p] for p in pair_paths)))
        files.update(zip(pair_paths, pair, strict=True))
    for key, row in rows.items():
        path = icon_paths[key]
        files[w19.icon_path(row['icon'])] = rename_icon(sv_files[path], Path(path).stem, row['icon'])
    return files, w19.inventory(za_files), w19.inventory(sv_files)


def check():
    import W9_archive as A
    rows = {}
    with A.Game('violet', output=Path(r'D:\Games\Paldea\temp\su\cache')) as g:
        schema = bi.Schema(g.read(bi.SV_ITEMS + '.bfbs'))
        table = bi.indexed(schema.decode(g.read(bi.SV_ITEMS + '.bin'), enum_names=False)['values'], lambda r: r['Id'])
        symbols = bi.enum(schema, 'ItemID')
        names = Msg(g.read('message/dat/English/common/itemname.dat'), g.read('message/dat/English/common/itemname.tbl'))
        for sv, (symbol, slot, name, price, sort) in MATERIALS.items():
            r = table[sv]
            text = ''.join(chr(u) for u in names.get(label('itemname', sv))[0] if u)
            meta = (r['FieldPocket'], r['ItemType'], r['SlotMaxNum'], r['Price'], r['SortNum'], r['IconName'])
            if symbols[sv] != symbol or text != name or meta != (9, 12, 999, price, sort, SV_ICON):
                raise SystemExit(f'UK: SV material {sv} differs: {symbols[sv]} {text} {meta}')
            rows[str(sv)] = dict(sv_item=sv, za_item=slot, symbol=symbol, name=name, price=price, sort=sort,
                                 pocket=3, category=3, max_count=999, donor=DONOR, sv_icon=SV_ICON, icon=f'item_{slot:04d}')
    out = PRIVATE / 'items-01'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'UK_materials.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    return rows


if __name__ == '__main__':
    print(json.dumps(check())[:600] if sys.argv[1:] == ['check'] else __doc__)
