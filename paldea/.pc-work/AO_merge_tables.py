"""Merge additions to the three stock Z-A spawner tables into a fresh W5 overlay."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from struct import error as StructError
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from AC_build_spawns import OUTPUT, TABLE_KEYS, json_output, write_layer
from W9_boss_build import T, ZA, za_table
from W9_flat import Schema
from W9_flat_write import encode


LOGICAL = {key: T[key] + '.bin' for key in TABLE_KEYS}


class CheckedSchema(Schema):
    def _table(self, buf, table, obj, enum_names):
        if (table.vt < 0 or table.at < 0 or table.vt_len < 4 or table.vt_len % 2
                or table.obj_len < 4 or table.vt + table.vt_len > len(buf.d)
                or table.at + table.obj_len > len(buf.d)):
            raise ValueError(f'Invalid native table extent for {obj["name"]}')
        declared = {f['id'] for f in obj['fields'] if not f['deprecated']}
        for slot in range(table.slots):
            offset = table.off(slot)
            if offset and (slot not in declared or not 4 <= offset < table.obj_len):
                raise ValueError(f'Invalid, unknown or deprecated slot {slot} in {obj["name"]}')
        return super()._table(buf, table, obj, enum_names)


def groups(tree):
    if set(tree) != {'values'} or any(set(group) != {'root'} for group in tree['values']):
        raise ValueError('Expected native values/root table layout')
    return [group['root'] for group in tree['values']]


def read_layer(path):
    path = path.resolve(strict=True)
    manifest = path / 'overlay-manifest.json'
    if manifest.is_file():
        rows = json.loads(manifest.read_bytes())['files']
        result = {}
        for row in rows:
            logical = row.get('logical_path', row['relative_file'].removeprefix('romfs/'))
            if logical not in LOGICAL.values():
                continue
            source = (path / row['relative_file']).resolve(strict=True)
            if not source.is_relative_to(path) or logical in result:
                raise ValueError(f'Invalid or duplicate manifest entry: {source}')
            body = source.read_bytes()
            if len(body) != row['size'] or sha256(body).hexdigest() != row['sha256']:
                raise ValueError(f'Manifest digest or size mismatch: {source}')
            result[logical] = body
    else:
        romfs = path / 'romfs' if (path / 'romfs').is_dir() else path
        result = {logical: (romfs / logical).read_bytes() for logical in LOGICAL.values()
                  if (romfs / logical).is_file()}
    if not result:
        raise ValueError(f'No shared spawn tables found in {path}')
    return result


def differences(stock, candidate, field):
    """Compare stock per group, keeping stock transform names that repeat across groups."""
    known = {r[field] for group in stock for r in group}
    differences, added = [], []
    if len(candidate) < len(stock):
        differences.append({'kind': 'missing_stock_groups', 'count': len(stock) - len(candidate)})
    for index, rows in enumerate(candidate):
        expected = stock[index] if index < len(stock) else []
        native = [r for r in rows if r[field] in known]
        old_ids = [r[field] for r in expected]
        new_ids = [r[field] for r in native]
        if old_ids != new_ids:
            differences.append({'kind': 'stock_membership_or_order', 'group': index,
                                'missing': dict(Counter(old_ids) - Counter(new_ids)),
                                'extra': dict(Counter(new_ids) - Counter(old_ids))})
        old = {r[field]: r for r in expected}
        for row in native:
            previous = old.get(row[field])
            if previous is not None and previous != row:
                differences.append({'kind': 'stock_edit', 'group': index, 'id': row[field],
                                    'fields': [k for k in previous if previous[k] != row[k]]})
        added.extend((index, r) for r in rows if r[field] not in known)
    return differences, added


def merged(stock, sources):
    output, stock_changes, conflicts = {}, [], []
    for key, (_, tree, _) in stock.items():
        checked = CheckedSchema((ZA / (T[key] + '.bfbs')).read_bytes())
        original = groups(tree)
        result = [list(group) for group in original]
        field, logical = TABLE_KEYS[key], LOGICAL[key]
        rows_by_id = {}
        for layer, files in sources:
            if logical not in files:
                continue
            try:
                decoded = checked.decode(files[logical], enum_names=False)
                changes, added = differences(original, groups(decoded), field)
            except (ValueError, TypeError, KeyError, IndexError, OverflowError, StructError) as error:
                conflicts.append({'kind': 'invalid_table', 'layer': layer, 'table': key, 'error': str(error)})
                continue
            stock_changes.extend({'layer': layer, 'table': key, **change} for change in changes)
            for index, row in added:
                row_id = row[field]
                if not row_id:
                    conflicts.append({'kind': 'missing_key', 'layer': layer, 'table': key, 'group': index})
                    continue
                if row_id in rows_by_id:
                    old_layer, old_index, old_row = rows_by_id[row_id]
                    if old_layer == layer or (old_index, old_row) != (index, row):
                        conflicts.append({'kind': 'addition_collision', 'layer': layer, 'other_layer': old_layer,
                                          'table': key, 'id': row_id, 'groups': [old_index, index]})
                    continue
                rows_by_id[row_id] = layer, index, row
                while len(result) <= index:
                    result.append([])
                result[index].append(row)
        output[key] = (result, rows_by_id)

    ids = {key: {r[TABLE_KEYS[key]] for group in result for r in group}
           for key, (result, _) in output.items()}
    for row_id, (layer, _, row) in output['spawner'][1].items():
        entries = [e['encountDataId'] for e in row['encountDataInfoList'] or []]
        objects = [a['objectName'] for a in row['appearanceSpawnerObjectInfoList'] or []]
        for name, refs in [('encount', entries), ('transform', objects)]:
            missing = sorted({str(ref) for ref in refs if ref not in ids[name]})
            if missing or not refs:
                conflicts.append({'kind': 'missing_spawner_reference', 'layer': layer, 'id': row_id,
                                  'target_table': name, 'keys': missing})
    return output, stock_changes, conflicts


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('revision', help='fresh ao-merge-NN directory under private/w5')
    cli.add_argument('layers', type=Path, nargs='+', help='AC/AO or W9 overlay directories, or a W12 mod root')
    cli.add_argument('--additions-only', action='store_true',
                     help='discard reported stock edits, retaining only independent additions')
    args = cli.parse_args()
    if not re.fullmatch(r'ao-merge-\d{2,}', args.revision):
        cli.error('revision must match ao-merge-NN')
    dest = OUTPUT / args.revision
    if dest.exists():
        cli.error(f'Output already exists: {dest}')
    names = [str(p.resolve(strict=True)) for p in args.layers]
    if len(names) != len(set(names)):
        cli.error('Select each input layer once')
    sources = [(name, read_layer(path)) for name, path in zip(names, args.layers, strict=True)]
    stock = {key: za_table(key) for key in TABLE_KEYS}
    merged_tables, stock_changes, conflicts = merged(stock, sources)
    overlaps = defaultdict(list)
    for change in stock_changes:
        if change['kind'] == 'stock_edit':
            overlaps[change['table'], change['group'], change['id']].append(change['layer'])
    blocked = bool(conflicts or any(change['kind'] != 'stock_edit' or not args.additions_only
                                    for change in stock_changes))
    report = {'status': 'conflict' if blocked else 'ok', 'layers': [
        {'source': layer, 'sha256': {logical: sha256(body).hexdigest() for logical, body in files.items()}}
        for layer, files in sources], 'stock_changes': stock_changes, 'conflicts': conflicts,
        'overlapping_stock_edits': [{'table': table, 'group': group, 'id': key, 'layers': layers}
                                    for (table, group, key), layers in overlaps.items() if len(layers) > 1],
        'additions_only': args.additions_only,
        'added_rows': {key: len(rows) for key, (_, rows) in merged_tables.items()}}
    files = {}
    if not blocked:
        for key, (schema, original, raw) in stock.items():
            result, additions = merged_tables[key]
            tree = {'values': [{'root': g} for g in result]}
            body = encode(schema, tree) if additions else raw
            if schema.decode(body, enum_names=False) != tree:
                raise ValueError(f'Native-schema round-trip changed {key}')
            files[LOGICAL[key]] = (body, sha256(raw).hexdigest(),
                                   sum(map(len, groups(original))), len(additions))
    dest.mkdir()
    if files:
        write_layer(dest, args.revision, range(report['added_rows']['transform']), files)
    json_output(dest / 'AO_merge_report.json', report)
    print(json.dumps({'status': report['status'], 'report': str(dest / 'AO_merge_report.json'),
                      'stock_changes': len(stock_changes), 'conflicts': len(conflicts),
                      'added_rows': report['added_rows']}))
    return int(blocked)


if __name__ == '__main__':
    raise SystemExit(main())
