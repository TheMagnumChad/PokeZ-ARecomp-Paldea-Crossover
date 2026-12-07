"""IU: one release copy of each NPC placement/spawner table and of the W7 system flag table.

Several stages ship whole copies of these tables, so only one copy could win. The release mount merges them instead:
  - schema tables: a row is (group index, row id); a group may hold an id more than once, so the value is that list.
    Rows a stage leaves as stock say nothing. A row that a dependent stage rewrote replaces the older one. Two
    different versions with no dependency between them are a conflict, and so is a stage that drops stock rows.
  - system flags: a row is its name, so rows cannot differ; the union is appended to the W7 table, except the
    SIDECAR_FLAGS (listed in the report). An FNV collision or more rows than the save section holds is a conflict.
All conflicts of all tables are collected, written to the report and refused together.

  W21_tables.py --check      synthetic self-test, no game reads
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

_NPC = 'world/ik_data/field/npc'
_SPAWN = 'world/ik_data/field/npc_spawner'
_XFORM = 'world/ik_data/field/spawner_transform_data/placement_npc_spawner_transform/placement_npc_spawner_transform'
# logical path -> row id field
NPC_TABLES = {
    f'{_SPAWN}/placement_npc_spawner_data/placement_npc_spawner_data/placement_npc_spawner_data_array.bin': 'id',
    f'{_XFORM}/placement_npc_spawner_transform_array.bin': 'Name',
    f'{_NPC}/npc_asset_data/npc_asset_data/npc_asset_data.bin': 'assetId',
    f'{_NPC}/npc_object_template_data/npc_object_template_data/npc_object_template_data.bin': 'id',
    # LB: HJ carriers, JW raid gifts and JY story each append their own pokemon_data rows (id) to stock.
    'world/ik_data/field/pokemon/pokemon_data/pokemon_data/pokemon_data_array.bin': 'id',
}
FLAG_TABLE = 'ik_event/bin/flag/system_flag.bin'
FLAG_BASE_STAGE = 'w7-flags'
# JM: flags the release keeps out of the save section; the host's cv-sidecar module holds them (HB_install_world.md,
# "JM"). One-way booleans read and written only by our own tables: the DS DLC boss victories.
SIDECAR_FLAGS = ('CROSSOVER_DS_WON_',)
TABLES = (*NPC_TABLES, FLAG_TABLE)


def groups_of(tree):
    """Row lists of a table: values[i].root groups, or one flat root vector."""
    if set(tree) == {'values'}:
        return [group['root'] for group in tree['values']]
    return [tree['root']]


def keyed(tree, field):
    rows = {}
    for index, group in enumerate(groups_of(tree)):
        for row in group:
            rows.setdefault((index, row[field]), []).append(row)
    return rows


def merge_rows(name, field, stock, versions, newer):
    """versions: [(stage, decoded tree)]. newer(a, b): stage a is built on stage b.

    Returns (merged tree, conflicts, superseded)."""
    base = keyed(stock, field)
    stock_groups = len(groups_of(stock))
    conflicts, superseded, changed, groups = [], [], {}, stock_groups
    for stage, tree in versions:
        count = len(groups_of(tree))
        rows = keyed(tree, field)
        gone = [key for key in base if key not in rows]
        if count < stock_groups or gone:
            conflicts.append(dict(table=name, row=f'{len(gone)} stock rows dropped', group=None,
                                  versions=[[stage]], fields=[]))
        groups = max(groups, count)
        for key, value in rows.items():
            if base.get(key) != value:
                changed.setdefault(key, []).append((stage, value))
    chosen = {}
    for key, held in changed.items():
        stale = [value for stage, value in held
                 if any(newer(later, stage) and other != value for later, other in held)]
        live, distinct = [], []
        for _, value in held:
            if value not in distinct:
                distinct.append(value)
                if value not in stale:
                    live.append(value)
        holders = [sorted({s for s, v in held if v == value}) for value in distinct]
        if len(live) != 1:
            disputed = live or distinct
            fields = sorted({f for value in disputed for row, first in zip(value, disputed[0])
                             for f in row if row[f] != first.get(f)})
            conflicts.append(dict(table=name, group=key[0], row=key[1],
                                  versions=[h for h, v in zip(holders, distinct) if v in disputed],
                                  fields=fields or ['row count']))
            continue
        chosen[key] = live[0]
        if len(distinct) > 1:
            superseded.append(dict(table=name, group=key[0], row=key[1],
                                   kept=holders[distinct.index(live[0])],
                                   replaced=sorted({s for s, v in held if v != live[0]})))
    result = deepcopy(stock)
    if 'values' in result:
        result['values'] += [{'root': []} for _ in range(groups - stock_groups)]
    target = groups_of(result)
    for index, rows in enumerate(target):
        out, done = [], set()
        for row in rows:                      # stock order; an edited key keeps its first position
            key = (index, row[field])
            if key not in chosen:
                out.append(row)
            elif key not in done:
                out += chosen[key]
                done.add(key)
        for key, value in chosen.items():     # added keys, in stage order
            if key[0] == index and key not in base:
                out += value
        rows[:] = out
    return result, conflicts, superseded


def merge_names(base, versions, hash_of, bound):
    """base: the W7 names; versions: [(stage, names)]. Returns (new names, conflicts).

    New SIDECAR_FLAGS names are checked for collisions like the rest but take no row of the save section."""
    known = set(base)
    hashes = {hash_of(n): n for n in base}
    added, conflicts = [], []
    for stage, names in versions:
        for name in names:
            if name in known:
                continue
            key = hash_of(name)
            if key in hashes:
                conflicts.append(dict(table=FLAG_TABLE, group=None, row=name,
                                      versions=[[stage], [f'hash of {hashes[key]}']], fields=['hash']))
                continue
            known.add(name)
            hashes[key] = name
            added.append(name)
    total = len(base) + sum(not name.startswith(SIDECAR_FLAGS) for name in added)
    if total > bound:
        conflicts.append(dict(table=FLAG_TABLE, group=None, row=f'{total} rows, save section holds {bound}',
                              versions=[sorted({s for s, _ in versions})], fields=['row count']))
    return added, conflicts


def schema_codec(logical):
    """(stock tree, decode, encode) from the selected Z-A copy."""
    import W9_boss_build as B
    from W9_flat import Schema
    from W9_flat_write import encode

    schema = Schema((B.ZA / (logical[:-4] + '.bfbs')).read_bytes())

    def decode(body):
        return schema.decode(body, enum_names=False)

    return decode((B.ZA / logical).read_bytes()), decode, lambda tree: encode(schema, tree)


def flag_codec():
    from W7_sv_registration import SAVE_BOUND, append_rows, fnv, rows
    return (lambda body: rows(body)[1]), append_rows, fnv, SAVE_BOUND


def describe(row):
    where = row['table'].rsplit('/', 1)[-1]
    if row['group'] is not None:
        where += f' group {row["group"]}'
    sides = ' vs '.join('+'.join(side) for side in row['versions'])
    return f'{where} row {row["row"]}: {sides}' + (f' (differs: {",".join(row["fields"])})' if row['fields'] else '')


def merge_tables(inputs, newer, report=None, codec=schema_codec, flags=flag_codec):
    """inputs: {logical: [(stage, source path)]}, in mount order. Returns {logical: bytes}.

    A table whose copies are all identical keeps its bytes. Any conflict refuses the whole set."""
    out, conflicts, superseded, counts = {}, [], [], {}
    for logical, sources in inputs.items():
        bodies = [(stage, Path(path).read_bytes().replace(b'p1_wrld', b'p1_wrlv')) for stage, path in sources]
        counts[logical] = dict(inputs=[stage for stage, _ in bodies])
        if len({body for _, body in bodies}) == 1:
            out[logical] = bodies[0][1]
            continue
        if logical == FLAG_TABLE:
            names_of, append, hash_of, bound = flags()
            base = next((body for stage, body in bodies if stage == FLAG_BASE_STAGE), bodies[0][1])
            added, found = merge_names(names_of(base), [(s, names_of(b)) for s, b in bodies], hash_of, bound)
            conflicts += found
            moved = sorted(name for name in added if name.startswith(SIDECAR_FLAGS))
            added = [name for name in added if not name.startswith(SIDECAR_FLAGS)]
            counts[logical].update(base_rows=len(names_of(base)), appended=len(added), sidecar=moved)
            if not found:
                out[logical] = append(base, added)
            continue
        stock, decode, encode = codec(logical)
        field = NPC_TABLES[logical]
        tree, found, replaced = merge_rows(logical, field, stock, [(s, decode(b)) for s, b in bodies], newer)
        conflicts += found
        superseded += replaced
        before, after = sum(map(len, groups_of(stock))), sum(map(len, groups_of(tree)))
        counts[logical].update(stock_rows=before, merged_rows=after)
        if not found:
            body = encode(tree)
            if decode(body) != tree:
                raise ValueError(f'Merged table failed readback: {logical}')
            out[logical] = body
    if report:
        Path(report).write_text(json.dumps(dict(conflicts=conflicts, superseded=superseded, tables=counts),
                                           indent=1) + '\n', encoding='utf-8')
    if conflicts:
        shown = '\n  '.join(describe(row) for row in conflicts[:40])
        more = f'\n  ... and {len(conflicts) - 40} more' if len(conflicts) > 40 else ''
        raise ValueError(f'{len(conflicts)} table conflicts (report: {report}):\n  {shown}{more}')
    return out


def check():
    def tree(*groups):
        return {'values': [{'root': [dict(id=i, v=v) for i, v in group]} for group in groups]}

    stock = tree([('s', 0), ('d', 1), ('d', 2)], [])
    first = tree([('s', 0), ('d', 1), ('d', 2), ('a', 1)], [])
    later = tree([('s', 0), ('d', 1), ('d', 2), ('a', 2)], [('b', 1)], [('x', 1)])
    sibling = tree([('s', 0), ('d', 1), ('d', 2), ('a', 1)], [('c', 1)])

    def newer(a, b):
        return (a, b) == ('later', 'first')

    got, conflicts, replaced = merge_rows('t', 'id', stock, [('first', first), ('later', later),
                                                            ('sibling', sibling)], newer)
    assert not conflicts and got == tree([('s', 0), ('d', 1), ('d', 2), ('a', 2)], [('b', 1), ('c', 1)],
                                         [('x', 1)]), (got, conflicts)
    assert replaced[0]['kept'] == ['later'] and replaced[0]['replaced'] == ['first', 'sibling'], replaced
    _, conflicts, _ = merge_rows('t', 'id', stock, [('first', first), ('later', later)], lambda a, b: False)
    assert [(c['row'], c['versions'], c['fields']) for c in conflicts] == [('a', [['first'], ['later']], ['v'])]
    # one edit of a stock row merges; two different edits, or dropped stock rows, do not
    edit = tree([('s', 9), ('d', 1), ('d', 2)], [])
    got, conflicts, _ = merge_rows('t', 'id', stock, [('e', edit)], newer)
    assert not conflicts and got == edit
    _, conflicts, _ = merge_rows('t', 'id', stock, [('e', edit), ('f', tree([('s', 8), ('d', 1), ('d', 2)], []))],
                                 newer)
    assert len(conflicts) == 1
    _, conflicts, _ = merge_rows('t', 'id', stock, [('g', tree([('s', 0)], []))], newer)
    assert 'dropped' in conflicts[0]['row']
    assert merge_names(['a'], [('x', ['a', 'b']), ('y', ['b', 'c'])], str, 3) == (['b', 'c'], [])
    assert merge_names(['a'], [('x', ['A'])], str.lower, 9)[1][0]['fields'] == ['hash']
    assert 'holds 1' in merge_names(['a'], [('x', ['b'])], str, 1)[1][0]['row']
    moved = SIDECAR_FLAGS[0] + '0001'
    assert merge_names(['a'], [('x', ['a', moved])], str, 1) == ([moved], [])
    with TemporaryDirectory() as scratch:
        sources = []
        for stage, body in ((FLAG_BASE_STAGE, 'a'), ('ds', f'a {moved} b')):
            path = Path(scratch) / stage
            path.write_text(body)
            sources.append((stage, path))
        got = merge_tables({FLAG_TABLE: sources}, None, flags=lambda: (
            lambda body: body.decode().split(), lambda base, names: ' '.join([base.decode(), *names]).encode(), str, 2))
        assert got == {FLAG_TABLE: b'a b'}, got


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    check()
    print('NPC and flag table merge self-test passed')
