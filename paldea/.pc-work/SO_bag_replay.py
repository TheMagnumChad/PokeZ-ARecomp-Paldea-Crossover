"""Lead-only mirror replay using a disposable wardrobe selector alias."""

import json
from pathlib import Path
from shutil import copyfile
import sys

import SO_school_bags as bags
import W10I_uniforms as uniforms
from za_native_trace_packs import trace_rows


KEY = 'so_bag_mirror'
QA = bags.ae.PRIVATE / 'unified-za-qa'


def mount(index, data):
    if type(index) is not int or not 0 <= index < len(bags.SOURCE):
        raise ValueError('Unexpected school backpack index')
    label = f'so-bag-{index}-01'
    if data.resolve() != QA / label / 'data' or (data / 'mods').exists():
        raise ValueError('School backpack replay requires a fresh private QA mount')

    ae = bags.ae
    manifest = bags.verify()
    bag = manifest['bags'][index]
    uniform_source = uniforms.paths('uva')[0] / ae.QA_LAYER / 'romfs'
    target = data / 'mods/so/romfs'
    inventory = uniforms.prepared('uva')
    for logical in inventory:
        if logical not in bags.MSG:
            path = target / logical
            path.parent.mkdir(parents=True, exist_ok=True)
            copyfile(uniform_source / logical, path)

    # The retained mirror seed has stock bag ownership. Preview the new model
    # on its owned rows so a visual pass does not depend on a new save or purchase.
    root = bags.STAGE / 'romfs'
    budget = ae._Budget()
    item_path, group_path = (ae.TABLES[k] for k in ('item', 'group'))
    native_items = (root / item_path).read_bytes()
    items = bytearray(native_items)
    stock_groups = set()
    added = {r['sku'] for r in manifest['bags']}
    for row in ae.table_rows(ae.data_root(native_items, budget), 0):
        if row.scalar(2, 'I') == 8 and row.scalar(0, 'I') not in added:
            stock_groups.add(ae.direct_strings(row)[1])
            ae.string_at(items, row.field(3, required=True), bag['selector'])
    raw_groups = (root / group_path).read_bytes()
    aliases = {ae.direct_strings(row)[2]: bag['name']
               for row in ae.table_rows(ae.data_root(raw_groups, budget), 0)
               if ae.direct_strings(row)[0] in stock_groups}
    base = bags.names_for(uniform_source, manifest['bags'])
    replacements = {item_path: items, **ae.english_messages(base, aliases, rename=True)}
    for logical in root.rglob('*'):
        if logical.is_file():
            rel = logical.relative_to(root)
            path = target / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            if (payload := replacements.get(rel.as_posix())) is None:
                copyfile(logical, path)
            else:
                path.write_bytes(payload)
    return {'model': bag['model'], 'preview_aliases': len(stock_groups), 'additive_sku': bag['sku']}


def main(path):
    import run_unified_za_qa as qa

    plan = json.loads(Path(path).read_text(encoding='utf-8'))
    index = plan[KEY]
    label = f'so-bag-{index}-01'
    if plan['label'] != label or (QA / label).exists():
        raise ValueError('Expected a fresh SO capture label')
    qa.LAYERS[KEY] = 'SO_bag_replay'
    if result := qa.main(path):
        return result
    bag = bags.verify()['bags'][index]
    folder = bag['model'].rsplit('/', 1)[0] + '/'
    with (QA / label / 'romfs-reads.log').open('rb') as stream:
        seen = {raw.decode('utf-8') for raw, _, width, _ in trace_rows(stream) if width}
    hits = {p for p in seen if p.startswith(folder)}
    suffixes = {Path(p).suffix for p in hits}
    required = {'.trmdl', '.trmmt', '.trmsh', '.trmbf', '.trmtr', '.trskl', '.bntx'}
    ok = bag['model'] in hits and required <= suffixes
    print(json.dumps({'bag': bag['name'], 'selector_readback': ok,
                      'resource_types': sorted(suffixes), 'visual_review_required': True}))
    return int(not ok)


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1]))
