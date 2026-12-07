"""W6C (Claude, T3 child): width-preserving clone-and-append for schema-less Z-A FlatBuffer tables.

`wguess(data)` walks like W9_flat.guess but keeps each scalar's inline width ({'_s': fmt, 'v': value}).
`append(original, new_rows)` keeps the ORIGINAL file bytes as one untouched block (the W7_sv_registration
method), re-roots the table and appends freshly built rows after the original row vector. Every stock row
stays byte-identical and is checked on readback. Rows are cloned from a stock donor's wguess tree with
`replace(tree, mapping)`, so the field layout and scalar widths are the donor's own. Read/compute only.
"""
import copy
import struct
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_flat import Buf, guess, _plausible_string, _plausible_table
from W9_flat_write import Builder

FMT = {1: 'B', 2: 'H', 4: 'I', 8: 'Q'}


def _wtable(b, at, depth):
    t = b.table(at)
    offs = sorted({t.off(s) for s in range(t.slots) if t.off(s)} | {t.obj_len})
    out = {}
    for s in range(t.slots):
        o = t.off(s)
        if o:
            width = min(x for x in offs if x > o) - o
            out[f's{s}'] = _wvalue(b, at + o, width, depth)
    return out


def _wvalue(b, p, width, depth):
    if width < 4:
        w = 1 if width == 1 else 2
        return {'_s': FMT[w], 'v': b.u(FMT[w], p)}
    if p % 4 == 0 and depth > 0:
        s = _plausible_string(b, p)
        if s is not None:
            return s
        v = b.u('I', p)
        q = p + v
        if v and q % 4 == 0 and q + 4 <= len(b.d):
            n = b.u('I', q)
            if 0 < n < 100000 and q + 4 + 4 * n <= len(b.d):
                first = q + 4 + b.u('I', q + 4)
                if _plausible_table(b, first):
                    try:
                        return {'_vt': [_wtable(b, q + 4 + 4 * i + b.u('I', q + 4 + 4 * i), depth - 1) for i in range(n)]}
                    except (struct.error, ValueError):
                        pass
                ss = [_plausible_string(b, q + 4 + 4 * i) for i in range(n)]
                if all(x is not None for x in ss):
                    return {'_vs': ss}
            if _plausible_table(b, q):
                return {'_t': _wtable(b, q, depth - 1)}
            raise ValueError(f'ambiguous offset-like field at {p:#x}; pick another donor')
    w = 8 if width >= 8 and p % 8 == 0 and width < 12 else 4
    return {'_s': FMT[w], 'v': b.u(FMT[w], p)}


def wguess(data, depth=12):
    b = Buf(data)
    return _wtable(b, b.u('I', 0), depth)


def row_tree(data, index, depth=12):
    """wguess tree of row `index` of the root s0 vector."""
    b = Buf(data)
    root = b.table(b.u('I', 0))
    v = b.deref(root.field_at(0))
    at = v + 4 + 4 * index
    return _wtable(b, at + b.u('I', at), depth)


def _emit(b, row):
    fields = []
    for key, v in row.items():
        slot = int(key[1:])
        if isinstance(v, str):
            fields.append((slot, 'offset', b.string(v)))
        elif '_vt' in v:
            fields.append((slot, 'offset', b.vector_of_offsets([_emit(b, x) for x in v['_vt']])))
        elif '_vs' in v:
            fields.append((slot, 'offset', b.vector_of_offsets([b.string(x) for x in v['_vs']])))
        elif '_t' in v:
            fields.append((slot, 'offset', _emit(b, v['_t'])))
        else:
            fields.append((slot, v['_s'], v['v']))
    return b.table(max((s for s, _, _ in fields), default=-1) + 1, fields)


def replace(tree, mapping):
    """Deep copy with exact whole-string replacements (no substring edits)."""
    def walk(o):
        if isinstance(o, str):
            return mapping.get(o, o)
        if isinstance(o, dict):
            return {k: walk(v) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v) for v in o]
        return o
    return walk(copy.deepcopy(tree))


def _rows(data):
    b = Buf(data)
    root = b.table(b.u('I', 0))
    if root.slots < 1 or not root.off(0) or any(root.off(s) for s in range(1, root.slots)):
        raise ValueError('expected a root table with only slot 0 (row vector)')
    v = b.deref(root.field_at(0))
    n = b.u('I', v)
    return [v + 4 + 4 * i + b.u('I', v + 4 + 4 * i) for i in range(n)]


def append(original, new_rows, *, replace_rows=None):
    positions = _rows(original)
    replace_rows = replace_rows or {}
    if any(not 0 <= i < len(positions) for i in replace_rows):
        raise ValueError('replacement row index out of range')
    b = Builder(max(1 << 16, 2 * len(original)))
    b.prepend_raw(original, 8)
    base = b.offset()          # original start, measured from the buffer end (trailing pad, if any, follows it)
    original_rows = [_emit(b, replace_rows[i]) if i in replace_rows else base - at
                     for i, at in enumerate(positions)]
    added = [_emit(b, r) for r in new_rows]
    vec = b.vector_of_offsets(original_rows + added)
    out = b.finish(b.table(1, [(0, 'offset', vec)]))
    shift = len(out) - base
    if out[shift:shift + len(original)] != original or shift % 8:
        raise ValueError('original block moved or changed')
    got = _rows(out)
    if (len(got) != len(positions) + len(new_rows)
            or any(got[i] != p + shift for i, p in enumerate(positions) if i not in replace_rows)):
        raise ValueError('original rows changed')
    for i, row in replace_rows.items():
        if row_tree(out, i) != row:
            raise ValueError(f'replacement row {i} did not read back')
    for i, r in enumerate(new_rows):
        if row_tree(out, len(positions) + i) != r:
            raise ValueError(f'added row {i} did not read back')
    return out


def self_test():
    b = Builder()
    rows = [b.table(2, [(0, 'offset', b.string('a')), (1, 'I', 14)]), b.table(2, [(0, 'offset', b.string('bb')), (1, 'B', 3)])]
    data = b.finish(b.table(1, [(0, 'offset', b.vector_of_offsets(rows))]))
    donor = row_tree(data, 0)
    assert donor == {'s0': 'a', 's1': {'_s': 'I', 'v': 14}}, donor
    new = replace(donor, {'a': 'paldea'})
    out = append(data, [new])
    assert row_tree(out, 2) == new and row_tree(out, 1) == row_tree(data, 1)
    assert guess(out)['s0']['_vector_of_tables'] == 3
    print('W6C_flat self-test ok', len(data), '->', len(out))


if __name__ == '__main__':
    self_test()
