"""Compose the SV picnic shops' native bag presentation and picker data during handoff."""
import json

import RL_shop_stock as rl
import W19_items as w19
from IF_recipe_picker import DONOR, host_table, item_table as extend_items
from W17_msg import Msg, write_dat, write_tbl
from W9_archive import IMAGES

bi, picker, qy = rl.bi, rl.picker, rl.qy
MOD = 'rr-picnic-goods'


def item_table(base, mapping, private, items):
    rows = bi.indexed(bi.tables(base), lambda row: bi.scalar(row, 0))
    pocket, category = (bi.scalar(rows[DONOR], field) for field in (1, 5))
    qy.require((pocket, category) == (3, 3), 'Picnic goods donor pocket/category changed')
    last_sort = max(bi.scalar(row, 7) for row in rows.values() if bi.scalar(row, 1) == pocket)
    additions = []
    for offset, sv in enumerate(sorted(private, key=lambda sv: (items[sv]['SortNum'], sv)), 1):
        item = items[sv]
        qy.require((item['FieldPocket'], item['ItemType'], item['FieldFunctionType'], item['SlotMaxNum'])
                   == (7, 13, 0, 999), f'SV item {sv} no longer fits the picnic goods donor')
        za = mapping[sv]
        additions.append(dict(za_item=za, dev_name=f'RL_{sv}', price=item['Price'], sort=last_sort + offset,
                              icon=f'item_{za:04d}'))
    bi.verify_bag(additions)
    blob = extend_items(base, additions)
    mounted = bi.indexed(bi.tables(blob), lambda row: bi.scalar(row, 0))
    for row in additions:
        actual = mounted[row['za_item']]
        # The native sell lookup (0x2acd4d0) is item_data Price / 4. The shop hook only overrides buying.
        qy.require([bi.scalar(actual, slot) for slot in (1, 4, 5, 6, 7)] ==
                   [pocket, row['price'], category, 999, row['sort']], 'Picnic goods metadata did not round trip')
    return blob


def recipe_table(root, mapping, table):
    recipes = json.loads((root / 'host/recipes.json').read_bytes())
    plates = json.loads((root / 'host/plates.json').read_bytes())['plate_of']
    if isinstance(plates, dict):
        plates = {int(k): v for k, v in plates.items()}
    raw = (root / 'host/recipes.bin').read_bytes()
    qy.require(len(recipes) == 151 and host_table(recipes, plates) == raw, 'IF recipe stage is inconsistent')
    bag = {bi.scalar(row, 0) for row in bi.tables(table)}
    for recipe in recipes:
        for item in recipe['ingredients']:
            za = mapping[item['sv_item']]
            qy.require(za in bag, f'IF recipe {recipe["index"]} uses unmounted item {za}')
            item['za_item'] = za
    return host_table(recipes, plates)


def presentation(source, item_of, items, mounted):
    from QG_item_text import put
    from W17_dex import placeholder

    paths = [w19.message_stem(lang, bank) for lang in w19.LANGUAGES for bank in w19.BANKS]
    stock = bi.read_members(IMAGES['za'], [stem + ext for stem in paths for ext in ('.dat', '.tbl')])
    paths = [w19.message_stem(picker.SV_LANG.get(lang, lang), bank, 'message')
             for lang in w19.LANGUAGES for bank in w19.BANKS]
    bank_files = bi.read_members(source.romfs, sorted({stem + ext for stem in paths for ext in ('.dat', '.tbl')}),
                                 optional=True)
    result = {}
    for lang in w19.LANGUAGES:
        for bank in w19.BANKS:
            stem = w19.message_stem(lang, bank)
            stock_bank = Msg(stock[stem + '.dat'], stock[stem + '.tbl'])
            mounted_pair = [mounted(stem + ext) for ext in ('.dat', '.tbl')]
            qy.require(all(mounted_pair) or not any(mounted_pair), f'Incomplete base text bank {stem}')
            dest = Msg(*mounted_pair) if all(mounted_pair) else stock_bank
            lang_sv = picker.SV_LANG.get(lang, lang)
            src = w19.message_stem(lang_sv, bank, 'message')
            qy.require(all(src + ext in bank_files for ext in ('.dat', '.tbl')),
                       f'Missing SV {lang_sv}/{bank} message pair')
            original = Msg(bank_files[src + '.dat'], bank_files[src + '.tbl'])
            target = 'ITEMINFO' if bank == 'iteminfo' else 'ITEMNAME'
            for sv, za in item_of.items():
                line = original.get(f'{target}_{sv:03}')
                if bank not in ('itemname', 'iteminfo') and (line is None or placeholder(line[0])):
                    names = w19.message_stem(lang_sv, 'itemname', 'message')
                    names = Msg(bank_files[names + '.dat'], bank_files[names + '.tbl'])
                    line = names.get(f'ITEMNAME_{sv:03}')
                qy.require(line is not None and not placeholder(line[0]), f'Missing SV shop text for {sv} {lang}/{bank}')
                label = f'{target}_{za:03}'
                prior = dest.get(label)
                qy.require(prior is None or placeholder(prior[0]) or prior in (line, stock_bank.get(label)),
                           f'RR would replace a different named item at {stem}:{label}')
                put(dest, label, line)
            result[stem + '.dat'] = write_dat(dest.lines)
            result[stem + '.tbl'] = write_tbl(dest.labels_with_max())
    icon_paths = {sv: w19.icon_path(items[sv]['IconName'], 'appli') for sv in item_of}
    icons = bi.read_members(source.romfs, sorted(set(icon_paths.values())))
    from trinity import bntx_textures
    for sv, za in item_of.items():
        key = f'item_{za:04d}'
        original = f"item_{int(items[sv]['IconName'][5:]):04d}"
        blob = picker.rename_icon(icons[icon_paths[sv]], original, key)
        texture, = bntx_textures(blob)
        qy.require((texture.depth, texture.layers, len(texture.data)) == (1, 1, 40960),
                   f'{original}: incompatible W19 item texture')
        result[w19.icon_path(key)] = blob
    return result


def mount(packaged, layer, receipt, profile, *, source, picker_root=rl.PICKER, item_base=None):
    qy.require(source is not None, 'RR needs the selected SV source')
    roots = [romfs for folder in (packaged, layer) for romfs in (folder / 'mods').glob('*/romfs')]

    def mounted(rel):
        versions = {(root / rel).read_bytes() for root in roots if (root / rel).is_file()}
        qy.require(len(versions) <= 1, f'Conflicting RR base for {rel}')
        return versions.pop() if versions else None

    base = mounted(bi.ZA_ITEMS) or item_base
    qy.require(base is not None, 'Release item_data is missing')
    buys, lineups, prices, mapping, active, private, items = rl.build_stock(base, source, profile, picker_root)
    table = item_table(base, mapping, private, items)
    files = presentation(source, {sv: mapping[sv] for sv in sorted(active | private)}, items, mounted)
    files[bi.ZA_ITEMS] = table
    recipes = recipe_table(picker_root, mapping, table)
    mod = packaged / 'mods' / MOD
    mod.mkdir(parents=True)
    (mod / 'mod.json').write_bytes(qy.ce.json_bytes(dict(name=MOD, version='1', author='RR')))
    for rel, raw in files.items():
        for root in roots:
            (root / rel).unlink(missing_ok=True)
        qy.replace(mod / 'romfs' / rel, raw)
    return rl.apply_receipt(receipt, buys), lineups, prices, recipes
