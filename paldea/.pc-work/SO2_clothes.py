"""Private Violet wardrobe stages for the Z-A player."""

import argparse
import json
from pathlib import Path, PurePosixPath
import subprocess
from tempfile import TemporaryDirectory

import SO2_fit as fit
import SO2_names as names
import SO_school_bags as bags


ae = names.ae
WORK = Path(__file__).resolve().parent
PRIVATE = ae.PRIVATE / 'w10'
# source SKU, ZA category, native template SKU, new SKU, group ID, stock store lineup and owned control SKU
ITEMS = {
    'shoes': (4001, 7, 8010101, 8350101, 737, 'dressup_02_shoes1_lineup', None),
    'socks': (6000, 6, 7020101, 7100101, 634, 'dressup_01_shoes1_lineup', 7010108),
    'hats': (5001, 3, 4070101, 4170101, 339, 'dressup_01_variety1_lineup', 4060105),
    'eyewear': (1001, 4, 5010101, 5090101, 410, 'dressup_03_eyewear1_lineup', None),
    'gloves': (2030, 5, 6010101, 6060101, 508, 'dressup_01_select4_lineup', 6020101),
}
DONOR_MODE = {'shoes': 'ver_01', 'socks': 'ver_01', 'hats': 'ver_01', 'eyewear': 'normal', 'gloves': 'normal'}
TABLES = ae.TABLES['item'], ae.TABLES['group'], ae.LINEUP


def stage(category):
    revision = 2 if category in ('eyewear', 'gloves') else 1
    return PRIVATE / f'so2-{category}-{revision:02d}'


def catalogue(category, entry, stock, budget):
    items = ae.table_rows(ae.data_root(stock[TABLES[0]], budget), 0)
    groups = ae.table_rows(ae.data_root(stock[TABLES[1]], budget), 0)
    _, cat, template, sku, group_id, lineup, shop_sku = ITEMS[category]
    item, = [row for row in items if row.scalar(0, 'I') == template and row.scalar(2, 'I') == cat]
    group, = [row for row in groups if ae.direct_strings(row)[0] == ae.direct_strings(item)[1]]
    shops = ae.table_rows(ae.data_root(stock[ae.LINEUP], budget), 0)
    shop, = [r for r in shops if ae.direct_strings(r)[0] == lineup]
    sale = [r.scalar(0, 'I') for r in ae.table_rows(shop, 1)]
    if shop_sku is None:
        cat_skus = {r.scalar(0, 'I') for r in items if r.scalar(2, 'I') == cat}
        shop_sku = next(p for p in sale if p in cat_skus)
    ae.check(all(r.scalar(1, 'I') != group_id for r in groups), 'Wardrobe group already used')
    sort = 1 + max(r.scalar(10, 'I') for r in items if r.scalar(2, 'I') == cat)
    fields = {1: entry['group'], 3: entry['selector'], 6: 'dressup_item_color_null'}
    # The stock shoe sound remains a native string on the cloned item row.
    fields.update({i: v for i, v in ae.direct_strings(item).items() if i not in fields})
    entry['lineup'], entry['shop_sku'] = lineup, shop_sku
    return {
        TABLES[0]: ae.append_rows(stock[TABLES[0]], item, [({0: sku, 9: 0, 10: sort}, fields, {})],
                                  budget, sorted_slot=0),
        TABLES[1]: ae.append_rows(stock[TABLES[1]], group, [({1: group_id}, {0: entry['group'], 2: entry['label']}, {})],
                                  budget),
        TABLES[2]: ae.add_lineup(stock[TABLES[2]], [sku], budget, lineup=lineup, stock_sku=shop_sku),
    }


def item_metadata(category, budget):
    source_id, cat, sku_in, sku, group_id, *_ = ITEMS[category]
    j = json.loads((ae.PRIVATE / 'chatgpt/AB/wardrobe_skus_01.json').read_bytes())
    source, = [row for row in j['sku_rows'] if row['dressup_itemid'] == source_id]
    stock = ae.za_members(TABLES, budget)
    row, = [r for r in ae.table_rows(ae.data_root(stock[TABLES[0]], budget), 0) if r.scalar(0, 'I') == sku_in]
    selector = ae.direct_strings(row)[3]
    model = '_'.join(selector.split('_')[:4])
    native_stem = f'ik_chara/model_pc/{model}/' + '_'.join(model.split('_')[:3])
    # Native p0 naming uses the category prefix followed by a four-digit model number.
    key = f'{model.split("_")[0]}_{model.split("_")[1][:3]}19{cat:02d}_00'
    folder = f'ik_chara/model_pc/{key}_sv'
    return stock, source, native_stem, {'category': cat, 'sku': sku, 'group_id': group_id,
                                        'source_sku': source_id, 'group': f'{category}_so2',
                                        'label': f'dressup_item_group_so2_{category}', 'source_label': source['name'],
                                        'model': f'{folder}/{key}.trmdl', 'selector': f'{key}_sv_normal_00',
                                        'icon': 'icons/item.png'}


def fitted(category, source, native, entry, budget):
    read_za = lambda paths: ae.za_members(paths, budget)
    model = source['model']
    stem = model.removesuffix('.trmdl')
    donor = fit.closure(model, ae.sv_members, budget)
    if category in ('hats', 'socks', 'gloves'):
        from SO2_native_shell import shell

        return shell(category, model, donor, native, entry, budget)
    folder = str(PurePosixPath(entry['model']).parent)
    material_name = PurePosixPath(stem + '.trmtr').name
    modes = donor[stem + '.trmmt']
    mode, = [r for r in ae.child_rows(ae.data_root(modes, budget), 2)
             if ae.direct_strings(r)[0] == DONOR_MODE[category]]
    alternatives = ae.references(mode, 1)
    mat_source = str(PurePosixPath(stem).parent / alternatives[0]) if alternatives else stem + '.trmtr'
    mat = donor[mat_source] if mat_source in donor else ae.sv_members([mat_source])[mat_source]
    rigs, parents = ae.rig_pair(budget)
    models, stats = fit.fit(model, donor, rigs, parents, budget)
    if category == 'eyewear':
        from SO2_native_shell import align_glasses

        stats.update(align_glasses(model, models, budget))
    out = {f'{folder}/{PurePosixPath(p).name}': raw for p, raw in models.items() if p != model}
    out[entry['model']] = models[model]
    material = f'{folder}/{material_name}'
    out[material] = fit.art_material(mat, mat_source, material, ae.sv_members, out, budget)
    extra = None
    if category == 'shoes':
        path = native + '.trmmt'
        native_map = fit.wardrobe_mode(read_za([path])[path], 'normal', '', budget, keep=('type_ftw',))
        option, = ae.child_rows(ae.data_root(native_map, budget), 2)
        props = ae.child_rows(option, 3)
        ae.check(ae.strings(props, 0) == ['type_ftw'], 'Native shoe coverage control missing')
        extra = native_map, props
    out[entry['model'].removesuffix('.trmdl') + '.trmmt'] = fit.wardrobe_mode(
        modes, DONOR_MODE[category], material_name, budget, extra=extra)
    entry['hidden'] = [ae.direct_strings(r)[0] for r in ae.child_rows(mode, 2)
                       if not r.scalar(1, 'B')]
    return out, stats


def read_stage(root):
    ae.check(root.resolve() == root, 'Redirected wardrobe stage')
    report = json.loads((root / 'manifest.json').read_bytes())
    ae.check(names.inventory_without_manifest(root) == report['files'], 'Wardrobe inventory differs')
    names.verify_names(root, report['items'])
    budget = ae._Budget()
    item, = report['items']
    i, g, l = [ae.table_rows(ae.data_root((root / 'romfs' / path).read_bytes(), budget), 0) for path in TABLES]
    row, = [r for r in i if r.scalar(0, 'I') == item['sku']]
    group, = [r for r in g if r.scalar(1, 'I') == item['group_id']]
    shop, = [r for r in l if ae.direct_strings(r)[0] == item['lineup']]
    ae.check(ae.direct_strings(row)[3] == item['selector'] and row.scalar(2, 'I') == item['category']
             and ae.direct_strings(row)[1] == ae.direct_strings(group)[0] == item['group']
             and ae.direct_strings(group)[2] == item['label']
             and any(r.scalar(0, 'I') == item['sku'] for r in ae.table_rows(shop, 1)), 'Native catalogue join differs')
    return report


def build(category, root):
    budget = ae._Budget()
    stock, source, native, entry = item_metadata(category, budget)
    files, stats = fitted(category, source, native, entry, budget)
    owners = ae.archive_members(ae.ZA_IMAGE, ae.ZA_IMAGE.stat().st_size, {ae.fnv(p) for p in files}, budget)
    ae.check(not any(owners.values()), 'Clothing stage shadows an archived stock path')
    files.update(catalogue(category, entry, stock, budget))
    translated, source_banks = names.localized([entry])
    files.update(translated)
    for path, payload in files.items():
        ae.check_path(path)
        dest = root / 'romfs' / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(payload)
    (root / 'icons').mkdir()
    blender = ae.PRIVATE / 'tools/blender-4.5.16-windows-x64/blender.exe'
    result = subprocess.run([str(blender), '-b', '--factory-startup', '--python-exit-code', '1',
                             '--python', str(WORK / 'SO2_icon.py'), '--', str(root), category, entry['model'],
                             ','.join(entry['hidden'])],
                            capture_output=True, text=True, timeout=120)
    ae.check(not result.returncode, 'Wardrobe icon failed: ' + result.stderr[-900:] + result.stdout[-900:])
    entry['name'] = names.Msg(*(translated[p] for p in names.bank_paths('English'))).text(entry['label'])
    report = {'category': category, 'items': [entry], 'fit': stats, 'files': names.inventory(root),
              'donor_banks': source_banks, 'uniform_banks': {p: ae.digest((bags.UNIFORMS / p).read_bytes()) for p in bags.MSG},
              'native_verified': False}
    names.write_manifest(root, report)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('category', choices=ITEMS)
    op = cli.add_mutually_exclusive_group(required=True)
    op.add_argument('--stage', action='store_true')
    op.add_argument('--check', action='store_true')
    args = cli.parse_args()
    root = stage(args.category)
    if args.stage and not root.exists():
        with TemporaryDirectory(prefix='so2-', dir=PRIVATE) as tmp:
            pending = Path(tmp) / root.name
            build(args.category, pending)
            read_stage(pending)
            pending.rename(root)
    report = read_stage(root)
    print(f"{root.name}: {report['items'][0]['name']}, {len(report['files'])} files verified")


if __name__ == '__main__':
    main()
