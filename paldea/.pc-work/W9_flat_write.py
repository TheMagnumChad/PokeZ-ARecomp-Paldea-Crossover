"""W9: FlatBuffers writer.

* `encode(schema, value)` turns a value produced by `Schema.decode(..., enum_names=False)` back into a
  binary for the same reflection schema (tables, strings, scalars, structs, vectors of each).
* `encode_guess(tree)` rebuilds a schema-less table from the tree `W9_flat.guess` returns, but only when
  every leaf is a string (the Z-A event tables such as boss_btl_data_global.bin are like that). Each row
  keeps its original slot numbers.

Round-trip checks live in `W9_boss_build.py --self-test` (they need the private tables) and in the
synthetic `--self-test` here (no game data).
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_flat import SCALAR_FMT, Schema, guess  # noqa: E402


class Builder:
    def __init__(self, size=1 << 16):
        self.buf = bytearray(size)
        self.head = size
        self.minalign = 1
        self.vtables = {}

    def offset(self):
        return len(self.buf) - self.head

    def _grow(self):
        old = len(self.buf)
        self.buf = bytearray(old) + self.buf
        self.head += old

    def prep(self, size, additional):
        self.minalign = max(self.minalign, size)
        align = (~(self.offset() + additional) + 1) & (size - 1)
        while self.head < align + size + additional:
            self._grow()
        self.head -= align
        self.buf[self.head:self.head + align] = bytes(align)

    def place(self, fmt, value):
        self.head -= struct.calcsize(fmt)
        struct.pack_into('<' + fmt, self.buf, self.head, value)

    def prepend(self, fmt, value):
        self.prep(struct.calcsize(fmt), 0)
        self.place(fmt, value)

    def prepend_raw(self, data, align):
        self.prep(align, len(data))
        self.head -= len(data)
        self.buf[self.head:self.head + len(data)] = data

    def prepend_uoffset(self, target):
        self.prep(4, 0)
        self.place('I', self.offset() - target + 4)

    def string(self, text):
        data = text.encode('utf-8')
        self.prep(4, len(data) + 1)
        self.place('B', 0)
        self.head -= len(data)
        self.buf[self.head:self.head + len(data)] = data
        self.place('I', len(data))
        return self.offset()

    def vector_of_offsets(self, offsets):
        self.prep(4, 4 * len(offsets))
        for target in reversed(offsets):
            self.prepend_uoffset(target)
        self.place('I', len(offsets))
        return self.offset()

    def vector_of_scalars(self, fmt, values):
        width = struct.calcsize(fmt)
        self.prep(4, width * len(values))
        self.prep(width, width * len(values))
        for value in reversed(values):
            self.place(fmt, value)
        self.place('I', len(values))
        return self.offset()

    def vector_of_raw(self, items, width, align):
        self.prep(4, width * len(items))
        self.prep(align, width * len(items))
        for item in reversed(items):
            self.head -= width
            self.buf[self.head:self.head + width] = item
        self.place('I', len(items))
        return self.offset()

    def table(self, slots, fields):
        """fields: list of (slot, kind, payload); kind is a struct format, 'offset' or ('raw', align)."""
        start = self.offset()
        positions = [0] * slots
        # Larger scalars first keeps padding small; order inside a table is free.
        def size_of(field):
            kind = field[1]
            if kind == 'offset':
                return 4
            if isinstance(kind, tuple):
                return kind[1]
            return struct.calcsize(kind)
        for slot, kind, payload in sorted(fields, key=size_of):
            if kind == 'offset':
                self.prepend_uoffset(payload)
            elif isinstance(kind, tuple):
                self.prepend_raw(payload, kind[1])
            else:
                self.prepend(kind, payload)
            positions[slot] = self.offset()
        self.prepend('i', 0)
        obj = self.offset()
        while positions and positions[-1] == 0:
            positions.pop()
        entries = [obj - p if p else 0 for p in positions]
        vt = struct.pack(f'<{len(entries) + 2}H', (len(entries) + 2) * 2, obj - start, *entries)
        known = self.vtables.get(vt)
        if known is None:
            self.prep(2, len(vt))
            self.head -= len(vt)
            self.buf[self.head:self.head + len(vt)] = vt
            known = self.vtables[vt] = self.offset()
        struct.pack_into('<i', self.buf, len(self.buf) - obj, known - obj)
        return obj

    def finish(self, root):
        self.prep(self.minalign, 4)
        self.prepend_uoffset(root)
        return bytes(self.buf[self.head:])


# ---------------------------------------------------------------- schema-driven

def _enum_value(schema, ty, value):
    if isinstance(value, str):
        enum = schema.enums[ty['index']]
        for number, name in enum['values'].items():
            if name == value:
                return number
        raise ValueError(f'unknown enum name {value}')
    return value


def _struct_bytes(schema, obj, value):
    out = bytearray(obj['bytesize'])
    for f in obj['fields']:
        ty = f['type']
        if ty['base'] in SCALAR_FMT:
            struct.pack_into('<' + SCALAR_FMT[ty['base']], out, f['offset'], _enum_value(schema, ty, value[f['name']]))
        elif ty['base'] == 'Obj':
            inner = schema.objects[ty['index']]
            out[f['offset']:f['offset'] + inner['bytesize']] = _struct_bytes(schema, inner, value[f['name']])
        else:
            raise ValueError('unsupported struct member')
    return bytes(out)


def _struct_align(schema, obj):
    best = 1
    for f in obj['fields']:
        ty = f['type']
        if ty['base'] in SCALAR_FMT:
            best = max(best, struct.calcsize(SCALAR_FMT[ty['base']]))
        elif ty['base'] == 'Obj':
            best = max(best, _struct_align(schema, schema.objects[ty['index']]))
    return best


def _table(schema, b, obj, value):
    fields = []
    for f in obj['fields']:
        if f['deprecated'] or f['name'] not in value:
            continue
        v = value[f['name']]
        ty = f['type']
        base = ty['base']
        if base in SCALAR_FMT:
            v = _enum_value(schema, ty, v) if base != 'Bool' else bool(v)
            default = f['default_real'] if base in ('Float', 'Double') else f['default_integer']
            if base == 'Bool':
                default = bool(default)
            if v != default:
                fields.append((f['id'], SCALAR_FMT[base], v))
            continue
        if v is None:
            continue
        if base == 'String':
            fields.append((f['id'], 'offset', b.string(v)))
        elif base == 'Obj':
            inner = schema.objects[ty['index']]
            if inner['is_struct']:
                fields.append((f['id'], ('raw', _struct_align(schema, inner)), _struct_bytes(schema, inner, v)))
            else:
                fields.append((f['id'], 'offset', _table(schema, b, inner, v)))
        elif base == 'Vector':
            el = ty['element']
            if el in SCALAR_FMT:
                fields.append((f['id'], 'offset', b.vector_of_scalars(SCALAR_FMT[el], [_enum_value(schema, ty, x) for x in v])))
            elif el == 'String':
                fields.append((f['id'], 'offset', b.vector_of_offsets([b.string(x) for x in v])))
            elif el == 'Obj':
                inner = schema.objects[ty['index']]
                if inner['is_struct']:
                    raw = [_struct_bytes(schema, inner, x) for x in v]
                    fields.append((f['id'], 'offset', b.vector_of_raw(raw, inner['bytesize'], _struct_align(schema, inner))))
                else:
                    fields.append((f['id'], 'offset', b.vector_of_offsets([_table(schema, b, inner, x) for x in v])))
            else:
                raise ValueError(f'unsupported vector element {el}')
        else:
            raise ValueError(f'unsupported field type {base}')
    slots = max((f['id'] for f in obj['fields']), default=-1) + 1
    return b.table(slots, fields)


def encode(schema, value):
    b = Builder()
    return b.finish(_table(schema, b, schema.root, value))


# ---------------------------------------------------------------- schema-less (string-only trees)

def _guess_table(b, row):
    fields = []
    for key, v in row.items():
        slot = int(key[1:])
        if isinstance(v, str):
            fields.append((slot, 'offset', b.string(v)))
        elif isinstance(v, dict) and '_vector_of_tables' in v:
            fields.append((slot, 'offset', b.vector_of_offsets([_guess_table(b, x) for x in v['items']])))
        elif isinstance(v, dict) and '_vector_of_strings' in v:
            fields.append((slot, 'offset', b.vector_of_offsets([b.string(x) for x in v['items']])))
        elif isinstance(v, dict) and '_table' in v:
            fields.append((slot, 'offset', _guess_table(b, v['_table'])))
        else:
            raise ValueError(f'slot {key} is not string-like; refuse to rebuild this table')
    slots = max((s for s, _, _ in fields), default=-1) + 1
    return b.table(slots, fields)


def encode_guess(tree):
    b = Builder()
    return b.finish(_guess_table(b, tree))


def _self_test():
    tree = {'s0': {'_vector_of_tables': 2, 'items': [
        {'s0': 'common', 's6': 'global', 's13': 'boss_common'},
        {'s0': 'spn_x', 's1': 'btl_spn_x', 's7': 'ba_x', 's14': 'spn_y'}]}}
    data = encode_guess(tree)
    assert guess(data) == tree, guess(data)
    again = encode_guess(guess(data))
    assert again == data
    print('self-test ok', len(data), 'bytes')


if __name__ == '__main__':
    if '--self-test' in sys.argv:
        _self_test()
