"""Mount the three sealed W19 materials over the opening QA's active item and text providers."""
from hashlib import sha256
import json
from pathlib import Path

import BI_items as bi
import TF_items as tf
import W19_items as w19
from UK_items import MATERIALS
from W17_msg import Msg
from W9_archive import IMAGES
from W9X_titan import present, private_write

STAGE = w19.PRIVATE / 'w19/ur/items-04'
PREFIX = f'mods/{w19.MOD}/romfs/'
STEMS = tuple((bank, w19.message_stem(lang, bank)) for lang in w19.LANGUAGES for bank in w19.BANKS)
def checked():
    slots = {row[1] for row in MATERIALS.values()}
    doc = json.loads((STAGE / 'manifest.json').read_bytes())
    if (doc['kind'], doc['edition'], doc['material_presentation_sv_ids']) != (
            'w19-items-04', 'violet', sorted(MATERIALS)):
        raise ValueError('Expected the sealed UR Violet materials stage')
    relevant = ['W19_item_slots.json',
                *(PREFIX + stem + ext for _, stem in STEMS for ext in ('.dat', '.tbl')),
                *(PREFIX + w19.icon_path(f'item_{slot:04d}') for slot in slots)]
    files = {}
    for rel in relevant:
        body = (STAGE / rel).read_bytes()
        if sha256(body).hexdigest() != doc['files'][rel]['sha256']:
            raise ValueError(f'UR material file differs from its manifest: {rel}')
        files[rel] = body
    rows = [row for row in json.loads(files['W19_item_slots.json']) if row['sv_item'] in MATERIALS]
    if {row['za_item'] for row in rows} != slots:
        raise ValueError('Expected all three UR material slots')
    return rows, files


def mount(data, selected):
    from QF_estate import _target

    rows, files = selected
    slots = sorted(row['za_item'] for row in rows)

    def owner(rel):
        mods = present(data, rel)
        if len(mods) > 1:
            raise ValueError(f'Multiple active UR material providers for {rel}')
        return _target(Path(data), mods[0] if mods else 'ek5', rel)

    table = owner(bi.ZA_ITEMS)
    stock = bi.read_members(IMAGES['za'], [bi.ZA_ITEMS, *(stem + ext for _, stem in STEMS for ext in ('.dat', '.tbl'))])
    base = table.read_bytes() if table.is_file() else stock[bi.ZA_ITEMS]
    current = bi.indexed(bi.tables(base), lambda row: bi.scalar(row, 0))
    additions = []
    for row in rows:
        slot = row['za_item']
        if slot not in current:
            additions.append(row)
            continue
        prior = current[slot]
        if ([bi.scalar(prior, i) for i in (1, 4, 5, 6, 7)] !=
                [row[key] for key in ('pocket', 'price', 'category', 'max_count', 'sort')]
                or prior.b.string(prior.field_at(2)) != row['dev_name']):
            raise ValueError(f'Active UR material slot conflicts: {slot}')
    output = {table: bi.native_table(base, additions)} if additions else {}
    for bank, stem in STEMS:
        pair = [stem + ext for ext in ('.dat', '.tbl')]
        targets = [owner(rel) for rel in pair]
        stock_pair = [stock[rel] for rel in pair]
        active = [p.read_bytes() if p.is_file() else raw for p, raw in zip(targets, stock_pair, strict=True)]
        updated = tf.merge_bank(active, bank, Msg(*(files[PREFIX + rel] for rel in pair)),
                                Msg(*stock_pair), slots)
        output.update(zip(targets, updated, strict=True))
    for row in rows:
        rel = row['za_icon_member']
        output[owner(rel)] = files[PREFIX + rel]
    for target, body in output.items():
        private_write(target, body)
    return len(rows)
