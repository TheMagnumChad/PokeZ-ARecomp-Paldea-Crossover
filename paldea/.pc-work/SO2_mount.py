"""Compose independently selected wardrobe stages over the same native catalogue."""

import json
import os
from pathlib import Path

from SO2_fit import splice
from SO2_names import ZA_LANGS, Msg, add_lines, ae, bank_paths
from W21_inventory import digest, fit, members


ITEM, GROUP, LINEUP = ae.TABLES['item'], ae.TABLES['group'], ae.LINEUP
BANKS = {path for lang in ZA_LANGS for path in bank_paths(lang)}
SHARED = {ITEM, GROUP, LINEUP} | BANKS


def entries(report):
    if 'items' in report:
        return report['items']
    return [r | {'lineup': report['lineup'], 'shop_sku': 9010114} for r in report['bags']]


def merge(stages):
    """Merge only the selected stages' additive rows and message labels."""
    base, report = stages[0]
    main = (base / 'romfs')
    result = {p: (main / p).read_bytes() for p in SHARED}
    if len(stages) == 1:
        return result
    budget = ae._Budget()
    for path, field, index in ((ITEM, 'sku', 0), (GROUP, 'group_id', 1)):
        raw = result[path]
        vectors = [(raw, ae.table_rows(ae.data_root(raw, budget), 0))]
        for root, step in stages[1:]:
            add = (root / 'romfs' / path).read_bytes()
            ids = {r[field] for r in entries(step)}
            rows = ae.table_rows(ae.data_root(add, budget), 0)
            resolved = [r for r in rows if r.scalar(index, 'I') in ids]
            ae.check(len(resolved) == len(ids), 'Missing independent wardrobe catalogue rows')
            vectors.append((add, resolved))
        result[path] = splice(raw, 0, vectors, budget, sort_slot=0 if path == ITEM else None)

    for root, step in stages[1:]:
        for row in entries(step):
            result[LINEUP] = ae.add_lineup(result[LINEUP], [row['sku']], budget, lineup=row['lineup'],
                                          stock_sku=row['shop_sku'])
    for lang in ZA_LANGS:
        paths = bank_paths(lang)
        additions = {}
        for root, step in stages[1:]:
            donor = Msg(*[(root / 'romfs' / p).read_bytes() for p in paths])
            for row in entries(step):
                ae.check(row['label'] not in additions, 'Duplicate wardrobe message label')
                additions[row['label']] = donor.get(row['label'])
        result.update(zip(paths, add_lines(tuple(result[p] for p in paths), additions), strict=True))
    return result


def mount(target, roots):
    target = Path(target)
    ae.check(target.is_dir(), 'The Violet wardrobe stages require the mounted Uva uniforms')
    stages = [(root, json.loads((root / 'manifest.json').read_bytes())) for root in roots]
    for _, report in stages:
        for rel, expected in report['uniform_banks'].items():
            ae.check(rel in BANKS and digest(fit(target / rel)) == expected,
                     f'Wardrobe name bank has a different uniform base: {rel}')
    joined = merge(stages)
    for root, _ in stages:
        for rel, source in members(root / 'romfs'):
            if rel.as_posix() in SHARED:
                continue
            dest = target / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, fit(dest))
    for name, raw in joined.items():
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.unlink(missing_ok=True)
        dest.write_bytes(raw)
