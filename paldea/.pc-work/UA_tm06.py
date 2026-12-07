"""Prepare the gated Cortondo TM203 stock and price revision on D:."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import BI_items as bi
import CH_native as ch
import IJ_tms as ij
import QU_tm_stock as qu
import W6C_flat as flat
from HU_shop_price_build import compile_tables
from UA_moves08 import GATE, MOVE, STAGE as MOVES, W
from W9_flat_write import Builder

STAGE = ij.ROOT / 'tm-06'
PRICE = ij.ROOT / 'price-06'
TM, ITEM, TOWN = 203, 2951, 'Cortondo'
MODULE = 'ua-psych-up'


def require_host(manifest, env, label):
    """Release mount calls this with the lead-assigned host label and manifest."""
    block = manifest.get('ua_psych_up')
    ij.require(isinstance(block, dict) and block.get('switch') == GATE and manifest.get('build') == label
               and env.get(GATE) == 'on',
               'TM203 requires the assigned UA host and its Psych Up switch')
    ij.require(env.get('LARECOMP_QU_TM_STOCK') == '1' and env.get('LARECOMP_HM_SHOP_PRICE') == '1',
               'TM203 requires the QU stock filter and HU price hook')


def add_cortondo(raw, name):
    builder = Builder()
    builder.prepend_raw(raw, 8)
    base = builder.offset()
    rows = []
    for position, (key, items) in zip(flat._rows(raw), ch.lineup_rows(raw), strict=True):
        if key != name:
            rows.append(base - position)
            continue
        entries = sorted([(item, sort) for item, sort, flags in items if not flags] +
                         [(ITEM, 900 + TM)], key=lambda pair: pair[1])
        ij.require(len(entries) == len(items) + 1 and sum(i == ITEM for i, _ in entries) == 1,
                   'Unexpected Cortondo listing')
        offsets = [builder.table(3, [(0, 'I', item), (1, 'I', sort)]) for item, sort in entries]
        rows.append(builder.table(2, [(0, 'offset', builder.string(key)),
                                      (1, 'offset', builder.vector_of_offsets(offsets))]))
    return builder.finish(builder.table(1, [(0, 'offset', builder.vector_of_offsets(rows))]))


def stage():
    move_manifest = json.loads((MOVES / 'overlay-manifest.json').read_bytes())
    visual = move_manifest['moves08']
    ij.require(visual['move'] == MOVE and visual['switch'] == GATE, 'UA move stage required')
    personal, = (r for r in move_manifest['files'] if r['logical_path'] == W.PERSONAL)
    raw_personal = (MOVES / personal['relative_file']).read_bytes()
    ij.require(ij.digest(raw_personal) == personal['sha256'], 'UA personal data changed')
    eligible = sum(form['present'] and MOVE in (form['tm'] or []) for form in W.za_personal(raw_personal).values())
    ij.require(eligible > 0, 'No playable species can learn Psych Up via TM203')
    manifest = ij.checked(qu.STAGE)
    stock = (qu.STAGE / qu.MEMBER).read_bytes()
    ungated = (qu.SOURCE / qu.MEMBER).read_bytes()
    item_member = 'romfs/' + bi.ZA_ITEMS
    item, = (r for r in bi.tables((qu.STAGE / item_member).read_bytes()) if bi.scalar(r, 0) == ITEM)
    ij.require(tuple(bi.scalar(item, idx) for idx in (5, 6, 11)) == (6, 1, MOVE),
               'TM203 must teach Psych Up and have reusable TM category and cap')
    split = json.loads((ij.HU / 'sidecar/tm_split.json').read_bytes())['rows']
    row, = (r for r in split if r['tm'] == TM)
    ij.require((row['za_item'], row['sv_move'], row['route'], row['town']) == (ITEM, MOVE, 'store', TOWN),
               'TM203 placement source changed')

    store = manifest['stores'][TOWN]
    shop, lineup_id = store['shop'], store['shop'] + '_lineup'
    lineup = qu.gated_lineups(add_cortondo(ungated, lineup_id), manifest['stores'])
    expected = dict(ch.lineup_rows(stock))
    expected[lineup_id] = sorted(expected[lineup_id] + [(ITEM, (900 + TM) | qu.SORT_TAG, [qu.town_flag(TOWN)])],
                                 key=lambda item: item[1])
    ij.require(dict(ch.lineup_rows(lineup)) == expected, 'TM203 must be the only new listing')
    store['tms'] = sorted(store['tms'] + [TM])

    price_key = 'sidecar/shop_prices.json'
    prices = json.loads((qu.STAGE / price_key).read_bytes())
    ij.require(str(ITEM) not in prices['shops'][shop], 'TM203 already has a Cortondo price')
    prices['shops'][shop][str(ITEM)] = row['price']
    changes = {qu.MEMBER: lineup, price_key: ij.encode_json(prices)}
    manifest['files'].update({rel: ij.digest(body) for rel, body in changes.items()})
    manifest.update(revision=STAGE.name, psych_up_host={'module': MODULE, 'switch': GATE, 'mode': 'on'},
                    psych_up_moves=MOVES.name, tm203=dict(item=ITEM, taught_move=MOVE, town=TOWN))
    if not STAGE.exists():
        with TemporaryDirectory(dir=STAGE.parent, prefix='UA_tm_') as folder:
            pending = Path(folder) / 'stage'
            for rel in manifest['files']:
                body = changes[rel] if rel in changes else ij.long(qu.STAGE / rel).read_bytes()
                ij.put(pending / rel, body)
            ij.put(pending / 'manifest.json', ij.encode_json(manifest))
            pending.rename(STAGE)
    ij.require(ij.checked(STAGE) == manifest, 'TM06 readback differs')
    if not PRICE.exists():
        compile_tables([STAGE / price_key], PRICE)
    else:
        price = json.loads((PRICE / 'manifest.json').read_bytes())
        ij.require(price['sources'] == {str(STAGE / price_key): ij.digest(changes[price_key])} and
                   price['sha256'] == ij.digest((PRICE / 'shop_prices.bin').read_bytes()),
                   'Price06 staging differs')
    print(f'{STAGE.name} and {PRICE.name}: TM203, Cortondo badge gate, one reusable item at {row["price"]}, {eligible} teachable forms')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', action='store_true', required=True)
    parser.parse_args()
    stage()



