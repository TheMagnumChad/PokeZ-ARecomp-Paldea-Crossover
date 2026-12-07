"""MA: IF picker-03 = the recipe picker restaged on IJ tm-03 (resolves the IF/IJ item_data + item text overlap).

picker-02 was built on W19 items + stock Z-A text, so it carries neither IJ's TM item rows nor their names. This wrapper:
  * stages IF on IJ's item_data (IF's own `--base-romfs` path; base dir private/ma/if-base-01 holds item_data only);
  * merges IJ's TM names/descriptions into IF's 22 item text banks by label (IJ's tm-text-03 labels are sparse, up to
    ITEMNAME_2997, which IF's contiguous-layout rule refuses as a base, so the merge is row-level, not a base copy).
Output label IF/picker-03; picker-02 and the IJ layers are not touched.

  python -B MA_if_picker3.py stage    write private/ma/if-base-01 and private/IF/picker-03 (refuses existing outputs)
  python -B MA_if_picker3.py check    rebuild and compare with the staged layer, and confirm every IJ row is kept

Static only: no game, no lock, no compiler. Private D: only.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import IF_recipe_picker as IF  # noqa: E402

PRIVATE = IF.PRIVATE
IJ_TM = PRIVATE / 'chatgpt/IJ/tm-03/romfs'   # tm-04 repositions pickups only; item_data is identical
IJ_TEXT = PRIVATE / 'chatgpt/IJ/tm-text-03/romfs'
BASE = PRIVATE / 'ma/if-base-01'
IF.OUT = PRIVATE / 'IF/picker-03'
ITEM = 'world/exl/item_data/item_data/item_data.bin'
BANKS = ('itemname', 'iteminfo')
_original_build = IF.build


def stage_base():
    raw = (IJ_TM / ITEM).read_bytes()
    dest = BASE / ITEM
    if dest.exists():
        IF.require(dest.read_bytes() == raw, f'{dest} differs from IJ tm-03')
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)


def ij_rows():
    """{(lang, bank): {label: raw line}} for every IJ text row that differs from stock Z-A."""
    import BI_items as bi
    import W19_items as w19
    from W9_archive import IMAGES
    from W17_msg import read_dat, read_tbl

    paths = [w19.message_stem(lang, bank) + e for lang in w19.LANGUAGES for bank in BANKS for e in ('.dat', '.tbl')]
    stock = bi.read_members(IMAGES['za'], paths, launcher=bi.LAUNCHER)
    out = {}
    for lang in w19.LANGUAGES:
        for bank in BANKS:
            stem = w19.message_stem(lang, bank)
            s_lines, s_labels = read_dat(stock[stem + '.dat']), read_tbl(stock[stem + '.tbl'])[:-1]
            s_of = dict(zip(s_labels, s_lines))
            i_lines = read_dat((IJ_TEXT / (stem + '.dat')).read_bytes())
            i_labels = read_tbl((IJ_TEXT / (stem + '.tbl')).read_bytes())[:-1]
            IF.require(len(i_lines) == len(i_labels), f'{stem}: IJ text layout')
            out[(lang, bank)] = {lb: ln for lb, ln in zip(i_labels, i_lines) if s_of.get(lb) != ln}
    return out


def build3(base_romfs=None):
    import BI_items as bi
    import W19_items as w19
    from W9_archive import IMAGES
    from W17_msg import read_dat, read_tbl, write_dat, write_tbl

    files, manifest = _original_build(base_romfs)
    rows = ij_rows()
    changed = 0
    stock_paths = [w19.message_stem(lang, bank) + e for lang in w19.LANGUAGES for bank in BANKS for e in ('.dat', '.tbl')]
    stock = bi.read_members(IMAGES['za'], stock_paths, launcher=bi.LAUNCHER)
    for (lang, bank), add in rows.items():
        stem = w19.message_stem(lang, bank)
        lines, labels = read_dat(files[f'romfs/{stem}.dat']), read_tbl(files[f'romfs/{stem}.tbl'])
        end = labels.pop()
        s_of = dict(zip(read_tbl(stock[stem + '.tbl'])[:-1], read_dat(stock[stem + '.dat'])))
        at = {lb: i for i, lb in enumerate(labels)}
        for label, line in add.items():
            if label in at:
                IF.require(lines[at[label]] == s_of.get(label) or lines[at[label]] == line,
                           f'{stem}: IF and IJ both edit {label}')
                lines[at[label]] = line
            else:
                at[label] = len(labels)
                labels.append(label)
                lines.append(line)
            changed += 1
        labels.append(end)
        files[f'romfs/{stem}.dat'], files[f'romfs/{stem}.tbl'] = write_dat(lines), write_tbl(labels)
        IF.require(read_dat(files[f'romfs/{stem}.dat']) == lines, f'{stem}: readback')
    manifest['kind'] = 'if-picker-03'
    manifest['ij_merge'] = dict(item_base=str(IJ_TM / ITEM), text_base=str(IJ_TEXT), text_rows_merged=changed,
                                banks=sorted({f'{l}/{b}' for l, b in rows}))
    manifest['files'] = {k: dict(bytes=len(v), sha256=IF.digest(v)) for k, v in sorted(files.items())
                         if k != 'manifest.json'}
    files['manifest.json'] = IF.encode(manifest)
    return files, manifest


IF.build = build3


def row_facts(row):
    """Every scalar slot plus the two string slots (dev name, icon) of an item_data row."""
    import BI_items as bi
    scalars = tuple(bi.scalar(row, slot) if row.off(slot) else None for slot in range(row.slots))
    strings = tuple(row.b.string(row.field_at(slot)) if row.off(slot) else None for slot in (2, 3))
    return scalars, strings


def kept_ij_rows():
    """Every IJ item row and TM text line must read back unchanged from picker-03."""
    import BI_items as bi
    from W17_msg import read_dat, read_tbl

    ij = bi.indexed(bi.tables((IJ_TM / ITEM).read_bytes()), lambda row: bi.scalar(row, 0))
    out = bi.indexed(bi.tables((IF.OUT / 'romfs' / ITEM).read_bytes()), lambda row: bi.scalar(row, 0))
    IF.require(set(ij) <= set(out) and all(row_facts(ij[k]) == row_facts(out[k]) for k in ij),
               'picker-03 changed an IJ item row')
    kept = 0
    for (lang, bank), add in ij_rows().items():
        stem = f'ik_message/dat/{lang}/common/{bank}'
        lines = read_dat((IF.OUT / 'romfs' / (stem + '.dat')).read_bytes())
        labels = read_tbl((IF.OUT / 'romfs' / (stem + '.tbl')).read_bytes())[:-1]
        of = dict(zip(labels, lines))
        IF.require(all(of.get(lb) == ln for lb, ln in add.items()), f'{stem}: an IJ text line was lost')
        kept += len(add)
    return len(ij), len(out), kept


def main(argv):
    IF.require(argv[:1] in (['stage'], ['check']), __doc__)
    if argv[0] == 'stage':
        stage_base()
    else:
        IF.require(BASE.is_dir(), 'run stage first')
    IF.main([argv[0], '--base-romfs', str(BASE)])
    print(json.dumps(dict(zip(('ij_item_rows', 'picker03_item_rows', 'ij_text_lines_kept'), kept_ij_rows()))))


if __name__ == '__main__':
    main(sys.argv[1:])
