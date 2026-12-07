"""XU: read a Trinity PropertySheet payload (SV/Z-A scenes) into {field: value}.
Layout (decoded from SV world_traffic sheets): root {0 sheet name, 1 type name, 2 [ {0 [field]} ]};
field {0 name, 1 u8 type tag, 2 value table}. Tags: 3/7 string (slot 0), 9 nested fields (slot 0 = [field]),
1/2/4/5 numbers (the value table's only set slot; reported as (slot, i32, f32) when the type is not certain).
    parse(payload) -> (sheet name, {name: value})
"""
import struct


def _u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def _i32(b, o):
    return struct.unpack_from('<i', b, o)[0]


def _fields(b, t):
    vt = t - _i32(b, t)
    n = (struct.unpack_from('<H', b, vt)[0] - 4) // 2
    return [struct.unpack_from('<H', b, vt + 4 + 2 * i)[0] for i in range(n)]


def _ref(b, o):
    return o + _u32(b, o)


def _str(b, o):
    t = _ref(b, o)
    return b[t + 4:t + 4 + _u32(b, t)].decode('utf-8', 'replace')


def _vec(b, o):
    t = _ref(b, o)
    return [_ref(b, t + 4 + 4 * k) for k in range(_u32(b, t))]


def _field(b, t):
    f = _fields(b, t)
    name = _str(b, t + f[0]) if len(f) > 0 and f[0] else None
    tag = b[t + f[1]] if len(f) > 1 and f[1] else 0
    if len(f) < 3 or not f[2]:
        return name, None
    v = _ref(b, t + f[2])
    vf = _fields(b, v)
    if tag in (3, 7):
        return name, _str(b, v + vf[0]) if vf and vf[0] else ''
    if tag == 9:
        return name, dict(_field(b, e) for e in _vec(b, v + vf[0])) if vf and vf[0] else {}
    for slot, off in enumerate(vf):
        if off:
            raw = b[v + off:v + off + 4]
            if tag == 2:
                return name, round(struct.unpack('<f', raw)[0], 4)
            if tag in (1, 4):
                return name, struct.unpack('<i', raw)[0]
            return name, (slot, struct.unpack('<i', raw)[0], round(struct.unpack('<f', raw)[0], 4))
    return name, 0


def parse(payload):
    b = bytes(payload)
    root = _u32(b, 0)
    f = _fields(b, root)
    name = _str(b, root + f[0]) if f and f[0] else None
    out = {}
    if len(f) > 2 and f[2]:
        for body in _vec(b, root + f[2]):
            bf = _fields(b, body)
            if bf and bf[0]:
                for e in _vec(b, body + bf[0]):
                    k, v = _field(b, e)
                    out[k] = v
    return name, out


if __name__ == '__main__':
    import sys
    for p in sys.argv[1:]:
        print(parse(open(p, 'rb').read()))
