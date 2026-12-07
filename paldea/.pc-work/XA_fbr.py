"""XA: tiny reflection-driven flatbuffer decoder (bfbs schema + bin -> python dicts). Read-only helper.
  decode(bin_bytes, bfbs_bytes) -> dict of the root table (vectors -> lists, tables/structs -> dicts, enums -> ints)
"""
import struct

SCALAR = {2: '<?', 3: '<b', 4: '<B', 5: '<h', 6: '<H', 7: '<i', 8: '<I', 9: '<q', 10: '<Q', 11: '<f', 12: '<d', 1: '<B'}


def _tbl(b, t):
    vt = t - struct.unpack_from('<i', b, t)[0]
    n, _ = struct.unpack_from('<HH', b, vt)
    return [struct.unpack_from('<H', b, vt + 4 + 2 * i)[0] for i in range((n - 4) // 2)]


def _ref(b, at):
    return at + struct.unpack_from('<I', b, at)[0]


def _str(b, at):
    p = _ref(b, at)
    n = struct.unpack_from('<I', b, p)[0]
    return b[p + 4:p + 4 + n].decode('utf-8', 'replace')


def _f(b, t, offs, i, kind, default=0):
    if i >= len(offs) or not offs[i]:
        return default
    at = t + offs[i]
    if kind == 's':
        return _str(b, at)
    if kind == 'v':
        p = _ref(b, at)
        return [p + 4 + 4 * k for k in range(struct.unpack_from('<I', b, p)[0])]
    if kind == 't':
        return _ref(b, at)
    return struct.unpack_from(kind, b, at)[0]


def schema(s):
    root = struct.unpack_from('<I', s, 0)[0]
    ro = _tbl(s, root)
    objs = []
    for o in _f(s, root, ro, 0, 'v'):
        ot = _ref(s, o)
        oo = _tbl(s, ot)
        fields = []
        for fl in _f(s, ot, oo, 1, 'v'):
            ft = _ref(s, fl)
            fo = _tbl(s, ft)
            ty = _f(s, ft, fo, 1, 't')
            tyo = _tbl(s, ty)
            fields.append({'name': _f(s, ft, fo, 0, 's'), 'id': _f(s, ft, fo, 2, '<H'), 'offset': _f(s, ft, fo, 3, '<H'),
                           'base': _f(s, ty, tyo, 0, '<b'), 'elem': _f(s, ty, tyo, 1, '<b'), 'index': _f(s, ty, tyo, 2, '<i', -1)})
        objs.append({'name': _f(s, ot, oo, 0, 's'), 'fields': fields, 'struct': bool(_f(s, ot, oo, 2, '<?')),
                     'size': _f(s, ot, oo, 4, '<i')})
    rt = _f(s, root, ro, 4, 't')
    rname = _f(s, rt, _tbl(s, rt), 0, 's')
    return objs, next(i for i, o in enumerate(objs) if o['name'] == rname)


def _obj(b, objs, oi, at, inline=False):
    o = objs[oi]
    out = {}
    if o['struct'] or inline:
        for f in o['fields']:
            p = at + f['offset']
            if f['base'] in SCALAR:
                out[f['name']] = struct.unpack_from(SCALAR[f['base']], b, p)[0]
            elif f['base'] == 15:
                out[f['name']] = _obj(b, objs, f['index'], p, True)
        return out
    offs = _tbl(b, at)
    for f in o['fields']:
        slot = (f['offset'] - 4) // 2
        if slot >= len(offs) or not offs[slot]:
            continue
        p = at + offs[slot]
        bt = f['base']
        if bt in SCALAR:
            out[f['name']] = struct.unpack_from(SCALAR[bt], b, p)[0]
        elif bt == 13:
            out[f['name']] = _str(b, p)
        elif bt == 15:
            out[f['name']] = _obj(b, objs, f['index'], p, True) if objs[f['index']]['struct'] else _obj(b, objs, f['index'], _ref(b, p))
        elif bt == 14:
            v = _ref(b, p)
            n = struct.unpack_from('<I', b, v)[0]
            e = f['elem']
            if e in SCALAR:
                w = struct.calcsize(SCALAR[e])
                out[f['name']] = [struct.unpack_from(SCALAR[e], b, v + 4 + w * k)[0] for k in range(n)]
            elif e == 13:
                out[f['name']] = [_str(b, v + 4 + 4 * k) for k in range(n)]
            elif e == 15:
                so = objs[f['index']]
                if so['struct']:
                    out[f['name']] = [_obj(b, objs, f['index'], v + 4 + so['size'] * k, True) for k in range(n)]
                else:
                    out[f['name']] = [_obj(b, objs, f['index'], _ref(b, v + 4 + 4 * k)) for k in range(n)]
    return out


def decode(data, bfbs):
    objs, ri = schema(bfbs)
    return _obj(data, objs, ri, _ref(data, 0))
