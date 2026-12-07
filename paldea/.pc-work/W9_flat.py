"""W9: small self-contained FlatBuffers reader.

* `Schema(bfbs_bytes)` parses a reflection schema (.bfbs) and `Schema.decode(bin_bytes)` turns a
  matching binary into plain JSON-able Python values with real field names.
* `guess(bin_bytes)` is a schema-less walker for tables that ship without a .bfbs: every vtable
  slot is reported with its inline width and the most plausible reading (string, vector of
  tables, sub-table, float, int).

Pure Python, reads bytes only. Self-test: `python W9_flat.py --self-test`.
"""
import struct
import sys

BASE = ('None', 'UType', 'Bool', 'Byte', 'UByte', 'Short', 'UShort', 'Int', 'UInt', 'Long', 'ULong',
        'Float', 'Double', 'String', 'Vector', 'Obj', 'Union', 'Array', 'Vector64')
SCALAR_FMT = {'UType': 'B', 'Bool': '?', 'Byte': 'b', 'UByte': 'B', 'Short': 'h', 'UShort': 'H',
              'Int': 'i', 'UInt': 'I', 'Long': 'q', 'ULong': 'Q', 'Float': 'f', 'Double': 'd'}


class Buf:
    def __init__(self, data):
        self.d = bytes(data)

    def u(self, fmt, at):
        return struct.unpack_from('<' + fmt, self.d, at)[0]

    def table(self, at):
        return Table(self, at)

    def deref(self, at):
        return at + self.u('I', at)

    def string(self, at):
        at = self.deref(at)
        n = self.u('I', at)
        return self.d[at + 4:at + 4 + n].decode('utf-8', 'replace')

    def root(self):
        return self.table(self.u('I', 0))


class Table:
    def __init__(self, buf, at):
        self.b, self.at = buf, at
        self.vt = at - buf.u('i', at)
        self.vt_len = buf.u('H', self.vt)
        self.obj_len = buf.u('H', self.vt + 2)
        self.slots = (self.vt_len - 4) // 2

    def off(self, slot):
        if slot >= self.slots:
            return 0
        return self.b.u('H', self.vt + 4 + 2 * slot)

    def field_at(self, slot):
        o = self.off(slot)
        return self.at + o if o else None


# ---------------------------------------------------------------- reflection schema

class Schema:
    def __init__(self, data):
        b = Buf(data)
        if b.d[4:8] != b'BFBS':
            raise ValueError('not_bfbs')
        root = b.root()
        self.objects = [self._object(b, t) for t in self._tables(b, root, 0)]
        self.enums = [self._enum(b, t) for t in self._tables(b, root, 1)]
        rt = root.field_at(4)
        self.root_name = self._object(b, b.table(b.deref(rt)))['name'] if rt else None
        self.root = next((o for o in self.objects if o['name'] == self.root_name), None)

    @staticmethod
    def _tables(b, t, slot):
        at = t.field_at(slot)
        if at is None:
            return []
        v = b.deref(at)
        return [b.table(b.deref(v + 4 + 4 * i)) for i in range(b.u('I', v))]

    @staticmethod
    def _str(b, t, slot):
        at = t.field_at(slot)
        return b.string(at) if at is not None else None

    @staticmethod
    def _scalar(b, t, slot, fmt, default=0):
        at = t.field_at(slot)
        return b.u(fmt, at) if at is not None else default

    def _type(self, b, t):
        return {'base': BASE[self._scalar(b, t, 0, 'b')], 'element': BASE[self._scalar(b, t, 1, 'b')],
                'index': self._scalar(b, t, 2, 'i', -1), 'fixed_length': self._scalar(b, t, 3, 'H'),
                'base_size': self._scalar(b, t, 4, 'I', 4), 'element_size': self._scalar(b, t, 5, 'I')}

    def _object(self, b, t):
        fields = []
        for f in self._tables(b, t, 1):
            ty = f.field_at(1)
            fields.append({'name': self._str(b, f, 0), 'type': self._type(b, b.table(b.deref(ty))),
                           'id': self._scalar(b, f, 2, 'H'), 'offset': self._scalar(b, f, 3, 'H'),
                           'default_integer': self._scalar(b, f, 4, 'q'),
                           'default_real': self._scalar(b, f, 5, 'd', 0.0),
                           'deprecated': bool(self._scalar(b, f, 6, 'B'))})
        fields.sort(key=lambda x: x['id'])
        return {'name': self._str(b, t, 0), 'fields': fields, 'is_struct': bool(self._scalar(b, t, 2, 'B')),
                'bytesize': self._scalar(b, t, 4, 'i')}

    def _enum(self, b, t):
        values = {}
        for v in self._tables(b, t, 1):
            values[self._scalar(b, v, 1, 'q')] = self._str(b, v, 0)
        ut = t.field_at(3)
        return {'name': self._str(b, t, 0), 'values': values, 'is_union': bool(self._scalar(b, t, 2, 'B')),
                'type': self._type(b, b.table(b.deref(ut))) if ut else None}

    # ------------------------------------------------------------ decoding with the schema
    def decode(self, data, *, enum_names=True):
        b = Buf(data)
        return self._table(b, b.root(), self.root, enum_names)

    def _enum_name(self, ty, value, on):
        if on and 0 <= ty['index'] < len(self.enums) and (ty['base'] in SCALAR_FMT or ty['element'] in SCALAR_FMT):
            name = self.enums[ty['index']]['values'].get(value)
            if name is not None:
                return name
        return value

    def _table(self, b, t, obj, en):
        out = {}
        for f in obj['fields']:
            if f['deprecated']:
                continue
            ty = f['type']
            at = t.field_at(f['id'])
            base = ty['base']
            if base in SCALAR_FMT:
                if at is None:
                    v = f['default_real'] if base in ('Float', 'Double') else f['default_integer']
                    if base == 'Bool':
                        v = bool(v)
                else:
                    v = b.u(SCALAR_FMT[base], at)
                out[f['name']] = self._enum_name(ty, v, en) if base != 'UType' else v
                continue
            if at is None:
                out[f['name']] = None
                continue
            if base == 'String':
                out[f['name']] = b.string(at)
            elif base == 'Obj':
                o = self.objects[ty['index']]
                out[f['name']] = self._struct(b, at, o, en) if o['is_struct'] else self._table(b, b.table(b.deref(at)), o, en)
            elif base == 'Vector':
                out[f['name']] = self._vector(b, b.deref(at), ty, en)
            elif base == 'Union':
                tag = out.get(f['name'] + '_type', 0)
                enum = self.enums[ty['index']]
                name = enum['values'].get(tag)
                o = next((x for x in self.objects if x['name'] == name or x['name'].endswith('.' + str(name))), None)
                out[f['name']] = {'_type': name, **self._table(b, b.table(b.deref(at)), o, en)} if o else None
            elif base == 'Array':
                out[f['name']] = '(fixed array)'
        return out

    def _struct(self, b, at, obj, en):
        out = {}
        for f in obj['fields']:
            ty = f['type']
            p = at + f['offset']
            if ty['base'] in SCALAR_FMT:
                out[f['name']] = self._enum_name(ty, b.u(SCALAR_FMT[ty['base']], p), en)
            elif ty['base'] == 'Obj':
                out[f['name']] = self._struct(b, p, self.objects[ty['index']], en)
            elif ty['base'] == 'Array':
                el = ty['element']
                if el in SCALAR_FMT:
                    w = struct.calcsize(SCALAR_FMT[el])
                    out[f['name']] = [b.u(SCALAR_FMT[el], p + i * w) for i in range(ty['fixed_length'])]
                else:
                    o = self.objects[ty['index']]
                    out[f['name']] = [self._struct(b, p + i * o['bytesize'], o, en) for i in range(ty['fixed_length'])]
        return out

    def _vector(self, b, v, ty, en):
        n = b.u('I', v)
        el = ty['element']
        p = v + 4
        if el in SCALAR_FMT:
            w = struct.calcsize(SCALAR_FMT[el])
            return [self._enum_name(ty, b.u(SCALAR_FMT[el], p + i * w), en) for i in range(n)]
        if el == 'String':
            return [b.string(p + 4 * i) for i in range(n)]
        if el == 'Obj':
            o = self.objects[ty['index']]
            if o['is_struct']:
                return [self._struct(b, p + i * o['bytesize'], o, en) for i in range(n)]
            return [self._table(b, b.table(b.deref(p + 4 * i)), o, en) for i in range(n)]
        return f'(vector of {el})'

    def describe(self):
        """Readable schema text (fbs-like)."""
        lines = [f'// root_type {self.root_name}']
        for e in self.enums:
            lines.append(f"enum {e['name']} {{ " + ', '.join(f'{v}={k}' for k, v in sorted(e['values'].items())) + ' }')
        for o in self.objects:
            kind = 'struct' if o['is_struct'] else 'table'
            lines.append(f"{kind} {o['name']} {{")
            for f in o['fields']:
                ty = f['type']
                if ty['base'] == 'Vector':
                    tn = '[' + (self.objects[ty['index']]['name'] if ty['element'] == 'Obj' else
                                self.enums[ty['index']]['name'] if 0 <= ty['index'] < len(self.enums) else ty['element']) + ']'
                elif ty['base'] == 'Obj':
                    tn = self.objects[ty['index']]['name']
                elif 0 <= ty['index'] < len(self.enums):
                    tn = self.enums[ty['index']]['name']
                else:
                    tn = ty['base']
                lines.append(f"  {f['name']}: {tn};  // id {f['id']}")
            lines.append('}')
        return '\n'.join(lines)


# ---------------------------------------------------------------- schema-less walker

def _plausible_table(b, at):
    if at % 4 or not 4 <= at < len(b.d) - 4:
        return False
    try:
        vt = at - b.u('i', at)
        if vt % 2 or not 0 <= vt < len(b.d) - 4:
            return False
        vl, ol = b.u('H', vt), b.u('H', vt + 2)
        if vl < 4 or vl % 2 or vl > 400 or ol < 4 or ol > 4096 or vt + vl > len(b.d):
            return False
        for s in range((vl - 4) // 2):
            o = b.u('H', vt + 4 + 2 * s)
            if o and o >= ol:
                return False
        return True
    except struct.error:
        return False


def _plausible_string(b, at):
    try:
        p = b.deref(at)
        if p % 4 or p + 4 > len(b.d):
            return None
        n = b.u('I', p)
        if n > 512 or p + 4 + n >= len(b.d) or b.d[p + 4 + n] != 0:
            return None
        s = b.d[p + 4:p + 4 + n]
        if all(32 <= c < 127 for c in s):
            return s.decode()
    except struct.error:
        pass
    return None


def guess(data, depth=6):
    b = Buf(data)
    return _guess_table(b, b.u('I', 0), depth)


def _guess_table(b, at, depth):
    t = b.table(at)
    offs = sorted({t.off(s) for s in range(t.slots) if t.off(s)} | {t.obj_len})
    out = {}
    for s in range(t.slots):
        o = t.off(s)
        if not o:
            continue
        width = min(x for x in offs if x > o) - o
        p = at + o
        out[f's{s}'] = _guess_value(b, p, width, depth)
    return out


def _guess_value(b, p, width, depth):
    if width == 1:
        return b.u('B', p)
    if width == 2:
        return b.u('H', p)
    if width >= 8 and p % 8 == 0 and width < 12:
        v = b.u('Q', p)
        return f'0x{v:016x}' if v > 0xffffffff else v
    v = b.u('I', p)
    s = _plausible_string(b, p)
    if s is not None:
        return s
    if depth > 0:
        q = p + v
        if q % 4 == 0 and q + 4 <= len(b.d) and v:
            n = b.u('I', q)
            if 0 < n < 100000 and q + 4 + 4 * n <= len(b.d):
                firsts = [q + 4 + b.u('I', q + 4)] if n else []
                if firsts and _plausible_table(b, firsts[0]):
                    try:
                        items = [_guess_table(b, q + 4 + 4 * i + b.u('I', q + 4 + 4 * i), depth - 1) for i in range(n)]
                        return {'_vector_of_tables': n, 'items': items}
                    except (struct.error, ValueError):
                        pass
                ss = [_plausible_string(b, q + 4 + 4 * i) for i in range(min(n, 64))]
                if all(x is not None for x in ss):
                    return {'_vector_of_strings': n, 'items': ss}
            if _plausible_table(b, q):
                try:
                    return {'_table': _guess_table(b, q, depth - 1)}
                except (struct.error, ValueError):
                    pass
            if 0 < n < 4096 and q + 4 + 4 * n <= len(b.d):
                return {'_vector_u32': n, 'items': [b.u('I', q + 4 + 4 * i) for i in range(min(n, 64))]}
    f = b.u('f', p)
    if v and 1e-4 < abs(f) < 1e7 and v not in range(0, 1 << 20):
        return round(f, 4)
    return v if v < 0x80000000 else b.u('i', p)


def _self_test():
    # Hand-built buffer: root table with one u32 field (=7) and one string ("ab").
    buf = bytearray()
    buf += struct.pack('<I', 12)          # root offset -> table at 12
    buf += struct.pack('<HHHH', 8, 12, 4, 8)  # vtable at 4: len 8, obj 12, slot0 @4, slot1 @8
    buf += struct.pack('<i', 12 - 4)      # table at 12: soffset to vtable at 4
    buf += struct.pack('<I', 7)           # slot0
    buf += struct.pack('<I', 4)           # slot1 -> string at 24
    buf += struct.pack('<I', 2) + b'ab\0\0'
    g = guess(bytes(buf))
    assert g == {'s0': 7, 's1': 'ab'}, g
    print('self-test ok')


if __name__ == '__main__':
    if '--self-test' in sys.argv:
        _self_test()
