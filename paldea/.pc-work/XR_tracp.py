"""XR: dump a .tracp (animation graph parameters): root.table(0) holds vectors (one per value type) of
{name, value...} tables; values printed as f32 and u32. Read-only. Usage: XR_tracp.py file.tracp [filter,...]"""
import struct, sys
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
from za_trinity import Table  # noqa: E402


def params(raw):
    top = Table.root(raw).table(0)
    for s in range(top.vlen // 2 - 2):
        if not top.has(s):
            continue
        o = top.pos + top.off(s)
        v = o + struct.unpack_from('<I', raw, o)[0]
        n = struct.unpack_from('<I', raw, v)[0]
        for i in range(min(n, 2000)):
            p = v + 4 + 4 * i
            t = Table(raw, p + struct.unpack_from('<I', raw, p)[0])
            name, vals = '', []
            for k in range(t.vlen // 2 - 2):
                if not t.has(k):
                    continue
                try:
                    st = t.string(k)
                    if st and st.isprintable() and len(st) < 80 and not name:
                        name = st
                        continue
                except Exception:  # noqa: BLE001
                    pass
                u = t.u32(k)
                vals.append((k, u, round(struct.unpack('<f', struct.pack('<I', u))[0], 4)))
            yield s, name, vals


if __name__ == '__main__':
    raw = open(sys.argv[1], 'rb').read()
    filt = sys.argv[2].split(',') if len(sys.argv) > 2 else []
    for s, name, vals in params(raw):
        if not filt or any(f in name for f in filt):
            print(s, name, vals)
