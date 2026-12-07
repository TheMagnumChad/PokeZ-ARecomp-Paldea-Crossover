"""XS: trigger-map composer (trigger_map_t2.bin and any other ik_event trigger table), modelled on VX_event_compose.
Several stages ship a WHOLE trigger table (each = stock rows + its own rows); only one file can win at mount, so the
loser's rows vanish. This composes them into one table over a common base (normally the stock table).

Row identity: (kind, params, n) where n counts earlier rows with the same (kind, params) in that file (stock has 2
such duplicates). Per provider, against the composition base:
  added   = rows whose identity is not in the base (anchored to the nearest preceding base row in the provider's order)
  changed = base identities whose row differs
  removed = base identities missing -> REFUSED (removal is never inferred from a whole-file copy)
Order rules (explicit): base rows keep base order; added rows go right after their anchor (anchor None = before row 0);
rows on the same anchor go in provider order (command line order), each provider's own order kept.
Chain edits: a provider whose declared own base (name=map@base) held exactly the earlier provider's row replaces it
(a later stage of the same chain edits its parent's row; counted as chain_replaced).
Collisions: one identity added by two providers with different rows, or one base row changed differently -> REFUSED,
naming both providers. The identical row from two providers is kept once (a shared lower layer, e.g. W6T's trainers).
Pre-battle call check: every added/changed talk row (kind 1) whose battle (cmd 23) has no stock call (cmd 22
[PokemonCenterEvent, W25C_vs]) earlier in its branch is counted per provider ('no_prebattle_call'); flagged, not refused.
Output keeps the base bytes untouched (rows are re-pointed, W6C_trigger.append style); reads back row for row.

    python -B XS_trigger_compose.py compose <out.bin> <base.bin> <name>=<provider.bin>[@<its own base.bin>] [...]   (exit 2 = REFUSED)
    python -B XS_trigger_compose.py census [<private dir>]      stages that ship a whole trigger_map_t2.bin
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W6C_flat as F  # noqa: E402
import W6C_trigger as T  # noqa: E402
from W9_flat_write import Builder  # noqa: E402

MAP = 'ik_event/bin/trigger/map/trigger_map_t2.bin'
PRE = {'code': 22, 'params': ['PokemonCenterEvent', 'W25C_vs']}   # stock pre-battle call (VT13/VT14, W6C_build tf21+)


def missing_call(r):
    """Talk-started (kind 1) trainer battles (cmd 23) with no pre-battle call earlier in the same branch."""
    if r['kind'] != 1:
        return 0
    pre = json.dumps(PRE, sort_keys=True)
    out = 0
    for b in r['branches']:
        flat = [c for g in b['cmds'] for c in g]
        out += sum(1 for i, c in enumerate(flat) if c.get('code') == 23
                   and not any(json.dumps(x, sort_keys=True) == pre for x in flat[:i]))
    return out


class Refused(Exception):
    pass


def ids(rows):
    seen, out = {}, []
    for r in rows:
        k = json.dumps([r['kind'], r['params']])
        out.append((k, seen.get(k, 0)))
        seen[k] = seen.get(k, 0) + 1
    return out


def delta(name, rows, base_ids, base_rows, own=None):
    """(added [(anchor, identity, row)], changed {identity: row}) of one provider against the composition base.
    own = rows of the revision the provider was built on (its declared base); rows equal to that revision are inherited,
    not the provider's, and drop out (a whole-map stage built on an older W6T then contributes only its own rows)."""
    J = lambda r: json.dumps(r, sort_keys=True)
    have = dict(zip(ids(rows), rows))
    gone = [i for i in (ids(own) if own is not None else base_ids) if i not in have]
    if gone:
        raise Refused(f'{name}: removes {len(gone)} row(s) of its base, e.g. {gone[0]}')
    mine = None if own is None else dict(zip(ids(own), own))
    base_of = dict(zip(base_ids, base_rows))
    added, changed, anchor = [], {}, None
    for i, r in zip(ids(rows), rows):
        if mine is not None and i in mine and J(mine[i]) == J(r):
            if i in base_of:
                anchor = i
            continue                                     # inherited from its own base
        if i in base_of:
            anchor = i
            if J(base_of[i]) != J(r):
                changed[i] = r
        else:
            added.append((anchor, i, r))
    return added, changed


def compose(base, providers):
    """base bytes, [(name, bytes) or (name, bytes, own_base_bytes)] -> (bytes, report)."""
    J = lambda r: json.dumps(r, sort_keys=True)
    brows = T.rows(base)
    bids = ids(brows)
    owner, row_of, changes, slots, report = {}, {}, {}, {}, {}
    chained = 0
    for name, data, *own in providers:
        own_rows = T.rows(own[0]) if own and own[0] else None
        parent = {} if own_rows is None else {i: J(r) for i, r in zip(ids(own_rows), own_rows)}
        added, changed = delta(name, T.rows(data), bids, brows, own_rows)
        for i, r in changed.items():
            if i in changes and J(changes[i][1]) != J(r):
                raise Refused(f'base row {i} changed differently by {changes[i][0]} and {name}')
            changes.setdefault(i, (name, r))
        new = 0
        for anchor, i, r in added:
            key = (i[0], J(r))                         # same (kind, params) + same row = shared lower layer
            if i[0] in owner and key not in row_of:
                held = next(k for k in row_of if k[0] == i[0])
                if parent.get(i) != held[1]:
                    raise Refused(f'collision {i[0]}: {owner[i[0]]} and {name} add different rows')
                # chain edit: this provider's own base held exactly the earlier row -> the later stage replaces it
                old = row_of.pop(held)
                for rows_ in slots.values():
                    for n_, x in enumerate(rows_):
                        if x is old:
                            rows_[n_] = r
                row_of[key] = r
                owner[i[0]] = name
                chained += 1
                continue
            if key not in row_of:
                row_of[key] = r
                owner[i[0]] = name
                slots.setdefault(anchor, []).append(r)
                new += 1
        report[name] = {'rows': len(added) + len(bids), 'added': len(added), 'new_in_merge': new,
                        'shared_with_earlier': len(added) - new, 'changed_base': len(changed),
                        'no_prebattle_call': sum(missing_call(r) for _, _, r in added) + sum(map(missing_call, changed.values()))}
    order = [('new', r) for r in slots.get(None, [])]
    for n, i in enumerate(bids):
        order.append(('new', changes[i][1]) if i in changes else ('base', n))
        order += [('new', r) for r in slots.get(i, [])]
    out = build(base, order)
    want = [r if k == 'new' else brows[r] for k, r in order]
    if [J(r) for r in T.rows(out)] != [J(r) for r in want]:
        raise Refused('composed table did not read back')
    report['_out'] = {'rows': len(want), 'base_rows': len(bids), 'changed_base': len(changes), 'chain_replaced': chained,
                      'no_prebattle_call': sum(missing_call(r) for k, r in order if k == 'new')}
    return out, report


def build(original, order):
    """W6C_trigger.append generalised: original bytes kept as one block, rows listed in `order`."""
    positions = F._rows(original)
    b = Builder(max(1 << 16, 2 * len(original)))
    b.prepend_raw(original, 8)
    start = b.offset()
    refs = [start - positions[x] if k == 'base' else T.emit_row(b, x) for k, x in order]
    out = b.finish(b.table(1, [(0, 'offset', b.vector_of_offsets(refs))]))
    shift = len(out) - start
    if out[shift:shift + len(original)] != original or shift % 8:
        raise Refused('base bytes moved')
    return out


def census(private):
    """Top-level stage folders under private/ holding a trigger_map_t2.bin (junctions not followed)."""
    import os
    out = {}
    for top, dirs, files in os.walk(private, followlinks=False):
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(top, d))
                   and not (os.path.isjunction(os.path.join(top, d)) if hasattr(os.path, 'isjunction') else False)]
        if 'trigger_map_t2.bin' in files and Path(top).as_posix().endswith('trigger/map'):
            rel = Path(top).relative_to(private).as_posix()
            stage = rel.split('/romfs/')[0].split('/mods/')[0].split('/variants/')[0]
            out.setdefault(stage, []).append(rel)
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    try:
        if a[:1] == ['compose'] and len(a) >= 4:
            provs = []
            for spec in a[3:]:                       # name=map.bin[@own_base.bin]
                name, rest = spec.split('=', 1)
                path, _, own = rest.partition('@')
                provs.append((name, Path(path).read_bytes(), Path(own).read_bytes() if own else None))
            data, rep = compose(Path(a[2]).read_bytes(), provs)
            Path(a[1]).write_bytes(data)
            print(json.dumps(rep))
        elif a[:1] == ['census']:
            c = census(Path(a[1] if a[1:] else 'D:/Games/Paldea/pc-agent-20261114/private'))
            for k, v in sorted(c.items()):
                print(f'{k}\t{len(v)}')
            print('stages:', len(c), 'files:', sum(map(len, c.values())))
        else:
            print(__doc__)
    except Refused as e:
        print('REFUSED:', e)
        raise SystemExit(2)
