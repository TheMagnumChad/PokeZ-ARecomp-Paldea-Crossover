"""Compose QY's ingredient and picnic stock from locally installed SV tables."""
import json
import BI_items as bi
import IF_recipe_picker as picker
import QY_seamless as qy
import sv_source
from W9_archive import IMAGES

SHOP_PARTS = {event: ('hc_rl_' + prefix.removeprefix('hc_'), 'shop_' + part)
              for event, (prefix, part) in qy.hm.INGREDIENTS.items()}
PICKER = picker.PRIVATE / 'IF/picker-03'


def source_tables(source, profile):
    from CH_census import SHOP_TABLES

    stems = (*SHOP_TABLES[1:], bi.SV_ITEMS)
    raw = bi.read_members(source.romfs, [stem + ext for stem in stems for ext in ('.bin', '.bfbs')])
    adjusted = raw
    if profile != 'stock':
        compass = sv_source.compass(source, allow_partial=source.edition == 'scarlet')
        adjusted = raw | {key: compass.read(key) for key in raw if key in compass.members()}

    def decode(files, stem):
        return bi.Schema(files[stem + '.bfbs']).decode(files[stem + '.bin'], enum_names=False)['values']

    def selected(files):
        shops = {r['id']: r['lineup'] for r in decode(files, stems[0])}
        lineup = decode(files, stems[1])
        return {event: sorted((r for r in lineup if r['lineupid'] == shops[part]), key=lambda r: r['sortnum'])
                for event, (_, part) in SHOP_PARTS.items()}

    stock, active = selected(raw), selected(adjusted)
    items = {r['Id']: r for r in decode(adjusted, bi.SV_ITEMS)}
    if profile != 'stock':
        stock_ids = {r['item'] for rows in stock.values() for r in rows}
        active_ids = {r['item'] for rows in active.values() for r in rows}
        # Compass can repurpose a delisted SV item. Preserve the original row for owned goods.
        items.update({r['Id']: r for r in decode(raw, bi.SV_ITEMS) if r['Id'] in stock_ids - active_ids})
    return stock, active, items


def build_stock(base, source, profile, picker_root=PICKER):
    import HU_shop_price_build as hu
    import W21_launch

    stock, active, items = source_tables(source, profile)
    manifest = json.loads((picker_root / 'manifest.json').read_bytes())
    item_of = {int(sv): za for sv, za in manifest['item_map'].items()}
    qy.require(manifest['kind'] == 'if-picker-03' and len(item_of) == len(set(item_of.values())) == 58,
               'Unexpected IF picker item map')
    stock_ids = {r['item'] for rows in stock.values() for r in rows}
    active_ids = {r['item'] for rows in active.values() for r in rows}
    qy.require(active_ids <= stock_ids, 'Compass added stock without a reserved compatibility slot')
    enum = bi.read_members(IMAGES['za'], [bi.ZA_ENUM])[bi.ZA_ENUM]
    reserved = bi.enum(bi.Schema(enum), 'ItemID').keys() | item_of.values()
    # Allocate from the stock catalogue so switching Compass keeps the same bag IDs.
    slots = [item for item in range(2311, 2348) if item not in reserved]
    missing = stock_ids - item_of.keys()
    qy.require(len(missing) <= len(slots), 'RL compatibility slot range exhausted')
    item_of.update(zip(sorted(missing), slots))
    table = bi.indexed(bi.tables(base), lambda row: bi.scalar(row, 0))
    prices, lineups, buys = {}, {}, {}
    for sv in sorted(active_ids | missing):
        za = item_of[sv]
        dev_name = f'IF_{sv}' if str(sv) in manifest['item_map'] else f'RL_{sv}'
        price = items[sv]['Price']
        qy.require(0 < price <= 9999999, f'Unsupported SV shop price for item {sv}')
        prices[za] = price
        if sv in missing:
            qy.require(za not in table, f'Private shop item slot {za} is occupied')
        elif za in table and sv not in picker.HERBA:
            row = table[za]
            qy.require(row.b.string(row.field_at(2)) == dev_name, f'Shop item slot {za} is occupied')
        else:
            qy.require(za in table, f'Missing picker item slot {za}')
    for event, rows in active.items():
        prefix, _ = SHOP_PARTS[event]
        for row in rows:
            badges, gate = row['gym_badge_num'], row['item_condkind']
            qy.require((gate == 0 and badges == 0 and not row['item_condvalue']) or
                       (gate == 3 and 1 <= badges <= 8 and row['item_condvalue'] == f'BADGE{badges}'),
                       f'Unsupported SV shop gate for {event}')
        for badges in range(9):
            lineup = [(item_of[row['item']], row['sortnum']) for row in rows if row['gym_badge_num'] <= badges]
            qy.require(lineup and len({item for item, _ in lineup}) == len(lineup), f'Invalid RL lineup {event}')
            lineups[prefix + str(badges)] = lineup
        buys[event] = (prefix, [])
    price_rows = {shop: {str(item): prices[item] for item, _ in lineup} for shop, lineup in lineups.items()}
    old_table, _ = W21_launch.price_table()
    base_prices = json.loads((old_table.parent.parent / 'tm-02/sidecar/shop_prices.json').read_bytes())['shops']
    qy.require(hu.make_table(base_prices) == old_table.read_bytes(), 'IJ price inputs differ from their seal')
    stock_hashes = {hu.fnv32(shop.encode()) for shop in hu.stock_shop_ids()}
    qy.require(not price_rows.keys() & base_prices.keys() and
               all(hu.fnv32(shop.encode()) not in stock_hashes for shop in price_rows), 'RL shop ID collision')
    blob = hu.make_table(base_prices | price_rows)
    return buys, lineups, blob, item_of, active_ids, missing, items


def apply_receipt(receipt, buys):
    says = dict(receipt['says'])
    menu_keys = {'W25C_qy_' + event.removeprefix('HC_SAY_') for event in buys}
    qy.require(sum(p['event'] in menu_keys for p in receipt['points']) == 6,
               'QY ingredient contact census changed')
    return dict(receipt, says={key: value for key, value in says.items() if key not in buys},
                buys=receipt['buys'] | {event: (*value, says[event]) for event, value in buys.items()})
