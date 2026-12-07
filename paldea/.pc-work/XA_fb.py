"""XA: schema-less flatbuffer row reader (root table field 0 = vector of row tables). Read-only helper."""
import struct


def _table(b, t):
    vt = t - struct.unpack_from('<i', b, t)[0]
    vlen, _ = struct.unpack_from('<HH', b, vt)
    return [struct.unpack_from('<H', b, vt + 4 + 2 * i)[0] for i in range((vlen - 4) // 2)]


def _string(b, at):
    try:
        p = at + struct.unpack_from('<I', b, at)[0]
        n = struct.unpack_from('<I', b, p)[0]
        if 0 < n < 200 and p + 4 + n < len(b) and b[p + 4 + n] == 0:
            s = b[p + 4:p + 4 + n]
            if all(32 <= c < 127 for c in s):
                return s.decode()
    except struct.error:
        pass
    return None


def field(b, t, off, kind):
    """kind: 's' string, 'i' i32, 'H' u16, 'B' u8, 'f' f32, 'v' vector of tables (list of table offsets), 't' table."""
    if kind == 's':
        return _string(b, t + off)
    if kind in 'vt':
        p = t + off + struct.unpack_from('<I', b, t + off)[0]
        if kind == 't':
            return p
        n = struct.unpack_from('<I', b, p)[0]
        return [p + 4 + 4 * i + struct.unpack_from('<I', b, p + 4 + 4 * i)[0] for i in range(n)]
    return struct.unpack_from('<' + kind, b, t + off)[0]


def rows(b):
    """Row tables of the root 'values' vector + each row's raw field offsets."""
    root = struct.unpack_from('<I', b, 0)[0]
    offs = _table(b, root)
    return [(r, _table(b, r)) for r in field(b, root, offs[0], 'v')]


def guess(b, r, offs):
    """[(field index, value)] with strings decoded and other fields as i32/u8 guesses (layout probe only)."""
    out = []
    for i, o in enumerate(offs):
        if not o:
            out.append((i, None))
            continue
        s = _string(b, r + o)
        out.append((i, s if s is not None else struct.unpack_from('<i', b, r + o)[0] if r + o + 4 <= len(b) else b[r + o]))
    return out
