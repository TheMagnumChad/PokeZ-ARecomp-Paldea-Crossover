"""W16: schema-less FlatBuffers walker for Violet tables that ship without a .bfbs.

Heuristic: each table field is classified as string, table, vector (of tables/strings/scalars)
or inline scalar by checking that the referenced bytes form a valid object. Field widths are
taken from the gap to the next field offset in the vtable. Read-only helper; no file writes.
"""
import struct


class Walk:
    def __init__(self, data):
        self.d = bytes(data)
        self.n = len(self.d)

    def u32(self, at):
        return struct.unpack_from('<I', self.d, at)[0]

    def i32(self, at):
        return struct.unpack_from('<i', self.d, at)[0]

    def vtable(self, table):
        if table < 0 or table + 4 > self.n:
            return None
        vt = table - self.i32(table)
        if vt < 0 or vt + 4 > self.n:
            return None
        vsize, tsize = struct.unpack_from('<HH', self.d, vt)
        if vsize < 4 or vsize % 2 or vt + vsize > self.n or tsize < 4 or table + tsize > self.n:
            return None
        offs = [struct.unpack_from('<H', self.d, vt + 4 + 2 * i)[0] for i in range((vsize - 4) // 2)]
        if any(o and (o < 4 or o >= tsize) for o in offs):
            return None
        return tsize, offs

    def is_string(self, at):
        if at + 4 > self.n:
            return None
        length = self.u32(at)
        end = at + 4 + length
        if length > 4096 or end >= self.n or self.d[end] != 0:
            return None
        raw = self.d[at + 4:end]
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            return None
        if any(ord(c) < 32 for c in text):
            return None
        return text

    def ref(self, at):
        if at % 4 or at + 4 > self.n:
            return None
        target = at + self.u32(at)
        return target if 0 < target < self.n else None

    def value(self, table, depth=0):
        layout = self.vtable(table)
        if layout is None or depth > 12:
            return None
        tsize, offs = layout
        present = sorted({o for o in offs if o})
        out = {}
        for index, off in enumerate(offs):
            if not off:
                continue
            nxt = [o for o in present if o > off]
            width = (nxt[0] if nxt else tsize) - off
            out[f'f{index}'] = self.field(table + off, width, depth)
        return out

    def field(self, at, width, depth):
        if width >= 4 and at % 4 == 0:
            target = self.ref(at)
            if target is not None:
                text = self.is_string(target)
                if text is not None and target > at:
                    return text
                if target > at and self.vtable(target) is not None:
                    sub = self.value(target, depth + 1)
                    if sub is not None:
                        return sub
                vec = self.vector(target, depth) if target > at else None
                if vec is not None:
                    return vec
        if width >= 8 and at % 8 == 0 and width == 8:
            return {'u64': struct.unpack_from('<Q', self.d, at)[0]}
        if width >= 4:
            i = self.i32(at)
            f = struct.unpack_from('<f', self.d, at)[0]
            if abs(i) < 1 << 20:
                return i
            return {'f': round(f, 6), 'i': i}
        if width == 2:
            return struct.unpack_from('<h', self.d, at)[0]
        return self.d[at]

    def vector(self, at, depth):
        if at + 4 > self.n:
            return None
        count = self.u32(at)
        if count == 0:
            return []
        if count > 100000 or at + 4 + count > self.n:
            return None
        items = []
        if at + 4 + 4 * count <= self.n:
            refs = [at + 4 + 4 * i + self.u32(at + 4 + 4 * i) for i in range(count)]
            if all(at < r < self.n for r in refs):
                strs = [self.is_string(r) for r in refs]
                if all(s is not None for s in strs):
                    return strs
                if all(self.vtable(r) is not None for r in refs):
                    items = [self.value(r, depth + 1) for r in refs]
                    if all(x is not None for x in items):
                        return items
            return {'vec32': [self.i32(at + 4 + 4 * i) for i in range(min(count, 64))], 'count': count}
        return {'vec8': list(self.d[at + 4:at + 4 + min(count, 64)]), 'count': count}

    def root(self):
        return self.value(self.u32(0))
