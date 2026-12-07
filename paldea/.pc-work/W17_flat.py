"""W17: minimal read-only FlatBuffers walker (tables, scalars, inline structs, vectors)."""
import struct


class Table:
    def __init__(self, buf, pos):
        self.buf, self.pos = buf, pos
        vt = pos - struct.unpack_from('<i', buf, pos)[0]
        self.vt_len, self.obj_len = struct.unpack_from('<HH', buf, vt)
        self.vt = vt

    def field_count(self):
        return (self.vt_len - 4) // 2

    def offset(self, slot):
        if 4 + slot * 2 >= self.vt_len:
            return 0
        return struct.unpack_from('<H', self.buf, self.vt + 4 + slot * 2)[0]

    def scalar(self, slot, fmt, default=0):
        off = self.offset(slot)
        return default if not off else struct.unpack_from('<' + fmt, self.buf, self.pos + off)[0]

    def struct(self, slot, fmt):
        off = self.offset(slot)
        return None if not off else struct.unpack_from('<' + fmt, self.buf, self.pos + off)

    def raw_at(self, slot):
        off = self.offset(slot)
        return None if not off else self.pos + off

    def _target(self, slot):
        off = self.offset(slot)
        if not off:
            return None
        at = self.pos + off
        return at + struct.unpack_from('<I', self.buf, at)[0]

    def table(self, slot):
        at = self._target(slot)
        return None if at is None else Table(self.buf, at)

    def vector_tables(self, slot):
        at = self._target(slot)
        if at is None:
            return []
        n = struct.unpack_from('<I', self.buf, at)[0]
        out = []
        for i in range(n):
            e = at + 4 + 4 * i
            out.append(Table(self.buf, e + struct.unpack_from('<I', self.buf, e)[0]))
        return out

    def vector_structs(self, slot, fmt):
        at = self._target(slot)
        if at is None:
            return []
        n = struct.unpack_from('<I', self.buf, at)[0]
        size = struct.calcsize('<' + fmt)
        return [struct.unpack_from('<' + fmt, self.buf, at + 4 + i * size) for i in range(n)]

    def string(self, slot):
        at = self._target(slot)
        if at is None:
            return None
        n = struct.unpack_from('<I', self.buf, at)[0]
        return self.buf[at + 4:at + 4 + n].decode('utf-8')


def root(buf):
    return Table(buf, struct.unpack_from('<I', buf, 0)[0])
