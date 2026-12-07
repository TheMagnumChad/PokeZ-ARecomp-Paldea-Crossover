"""W4T: pure-Python .trmtr reader (schema trinity/trmtr.fbs), so material probes need no flatc process.

Read-only. Returns the same dict shape as the toolkit's JSON (Materials -> Name, Shader[{Name, Values}],
Textures[{Name, File, Slot}], Samplers, FloatParams, Vec4fParams, IntParams, AlphaType).
"""
import struct


class _T:
    def __init__(self, d, at):
        self.d, self.at = d, at
        vt = at - struct.unpack_from('<i', d, at)[0]
        vsize = struct.unpack_from('<H', d, vt)[0]
        self.offs = [struct.unpack_from('<H', d, vt + 4 + 2 * i)[0] for i in range((vsize - 4) // 2)]

    def _o(self, i):
        return self.offs[i] if i < len(self.offs) else 0

    def scalar(self, i, fmt, default=0):
        o = self._o(i)
        return struct.unpack_from('<' + fmt, self.d, self.at + o)[0] if o else default

    def ref(self, i):
        o = self._o(i)
        if not o:
            return None
        p = self.at + o
        return p + struct.unpack_from('<I', self.d, p)[0]

    def string(self, i):
        p = self.ref(i)
        if p is None:
            return None
        n = struct.unpack_from('<I', self.d, p)[0]
        return self.d[p + 4:p + 4 + n].decode('utf-8', 'replace')

    def table(self, i):
        p = self.ref(i)
        return None if p is None else _T(self.d, p)

    def tables(self, i):
        p = self.ref(i)
        if p is None:
            return []
        n = struct.unpack_from('<I', self.d, p)[0]
        out = []
        for k in range(n):
            q = p + 4 + 4 * k
            out.append(_T(self.d, q + struct.unpack_from('<I', self.d, q)[0]))
        return out

    def struct_(self, i, n):
        o = self._o(i)
        return list(struct.unpack_from('<%df' % n, self.d, self.at + o)) if o else None


def read(body):
    d = bytes(body)
    root = _T(d, struct.unpack_from('<I', d, 0)[0])
    mats = []
    for m in root.tables(1):
        row = {'Name': m.string(0),
               'Shader': [{'Name': s.string(0), 'Values': [{'Name': v.string(0), 'Value': v.string(1)} for v in s.tables(1)]}
                          for s in m.tables(1)],
               'Textures': [{'Name': t.string(0), 'File': t.string(1), 'Slot': t.scalar(2, 'I')} for t in m.tables(2)],
               'Samplers': [{'RepeatU': s.scalar(9, 'I'), 'RepeatV': s.scalar(10, 'I')} for s in m.tables(3)],
               'FloatParams': [{'Name': f.string(0), 'Value': f.scalar(1, 'f')} for f in m.tables(4)],
               'LightParams': [{'Name': v.string(0), 'Value': v.struct_(1, 4)} for v in m.tables(6)],
               'Vec4fParams': [{'Name': v.string(0), 'Value': v.struct_(1, 4)} for v in m.tables(7)],
               'IntParams': [{'Name': v.string(0), 'Value': v.scalar(1, 'i')} for v in m.tables(9)],
               'AlphaType': m.string(15)}
        mats.append(row)
    return {'Field_00': root.scalar(0, 'I'), 'Materials': mats}


def flat(row):
    """Compact {param: value} view of one material row."""
    out = {'shader': row['Shader'][0]['Name'] if row['Shader'] else None}
    for s in row['Shader']:
        for v in s['Values']:
            out['s:' + v['Name']] = v['Value']
    for t in row['Textures']:
        out['t:' + t['Name']] = t['File']
    for f in row['FloatParams']:
        out['f:' + f['Name']] = round(f['Value'], 5)
    for v in row['Vec4fParams']:
        out['v:' + v['Name']] = [round(x, 5) for x in v['Value']] if v['Value'] else None
    for v in row['IntParams']:
        out['i:' + v['Name']] = v['Value']
    return out


if __name__ == '__main__':
    import json
    import sys
    from pathlib import Path
    data = read(Path(sys.argv[1]).read_bytes())
    print(json.dumps([flat(m) | {'name': m['Name']} for m in data['Materials']], indent=1))
