"""Lead-only wardrobe mirror replays for the staged Violet clothing categories."""

import json
from pathlib import Path
from shutil import copyfile
import sys

import SO2_clothes as clothes
import SO2_names as names
import W10I_uniforms as uniforms
from za_native_trace_packs import trace_rows


ae = names.ae
KEY = 'so2_mirror'
QA = ae.PRIVATE / 'unified-za-qa'


def mount(category, data):
    if category not in clothes.ITEMS or data.resolve() != QA / f'so2-{category}-01' / 'data':
        raise ValueError('Unexpected wardrobe mirror mount')
    if (data / 'mods').exists():
        raise ValueError('The wardrobe replay needs a fresh private profile')
    stage = clothes.stage(category)
    report = clothes.read_stage(stage)
    item, = report['items']
    uniform = uniforms.paths('uva')[0] / ae.QA_LAYER / 'romfs'
    dest = data / 'mods/so2/romfs'
    msg = names.bank_paths('English')
    for logical in uniforms.prepared('uva'):
        if logical not in msg:
            target = dest / logical
            target.parent.mkdir(parents=True, exist_ok=True)
            copyfile(uniform / logical, target)
    source = stage / 'romfs'
    native = (source / ae.TABLES['item']).read_bytes()
    patched = bytearray(native)
    budget = ae._Budget()
    group_keys = set()
    for row in ae.table_rows(ae.data_root(native, budget), 0):
        if row.scalar(2, 'I') == item['category'] and row.scalar(0, 'I') != item['sku']:
            group_keys.add(ae.direct_strings(row)[1])
            ae.string_at(patched, row.field(3, required=True), item['selector'])
    stock_groups = (source / ae.TABLES['group']).read_bytes()
    aliases = {fields[2]: item['name'] for row in ae.table_rows(ae.data_root(stock_groups, budget), 0)
               if (fields := ae.direct_strings(row))[0] in group_keys}
    localized = names.Msg(*[(source / p).read_bytes() for p in msg])
    original = tuple((uniform / p).read_bytes() for p in msg)
    official = dict(zip(msg, names.add_lines(original, {item['label']: localized.get(item['label'])}), strict=True))
    replacements = {ae.TABLES['item']: patched, **ae.english_messages(official, aliases, rename=True)}
    for leaf in source.rglob('*'):
        if leaf.is_file():
            rel = leaf.relative_to(source)
            dst = dest / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if (raw := replacements.get(rel.as_posix())) is None:
                copyfile(leaf, dst)
            else:
                dst.write_bytes(raw)
    return {'test_item': item['sku'], 'selector': item['selector'], 'owned_group_aliases': len(aliases)}


def main(path):
    import run_unified_za_qa as qa

    plan = json.loads(Path(path).read_bytes())
    category = plan[KEY]
    label = f'so2-{category}-01'
    if plan['label'] != label or (QA / label).exists():
        raise ValueError('Expected a fresh SO2 mirror replay')
    qa.LAYERS[KEY] = 'SO2_replay'
    if status := qa.main(path):
        return status
    stage = clothes.stage(category)
    item, = clothes.read_stage(stage)['items']
    trace = QA / label / 'romfs-reads.log'
    with trace.open('rb') as log:
        opened = {p.decode('utf-8') for p, _, n, _ in trace_rows(log) if n}
    directory = item['model'].rsplit('/', 1)[0] + '/'
    kinds = {Path(p).suffix for p in opened if p.startswith(directory)}
    required = {'.trmdl', '.trmmt', '.trmsh', '.trmbf', '.trmtr', '.bntx'}
    if category == 'hats':
        required.add('.trskl')
    passed = item['model'] in opened and required <= kinds
    print(json.dumps({'item': item['name'], 'selector_readback': passed, 'types': sorted(kinds),
                      'visual_review_required': True}))
    return int(not passed)


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1]))
