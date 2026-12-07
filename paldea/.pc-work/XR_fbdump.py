"""XR: schema-less FlatBuffer tree dump (strings, nested tables/vectors, scalars as u32+f32) for small Trinity
files (.traef/.tracp). Heuristic; read-only. Usage: XR_fbdump.py file [maxdepth]"""
import struct, sys


def dump(raw, maxd=6):
    out = []
    n = len(raw)

    def is_tab(p):
        if not (0 < p < n - 4):
            return False
        vt = p - struct.unpack_from('<i', raw, p)[0]
        if not (0 <= vt < n - 4):
            return False
        vl, tl = struct.unpack_from('<HH', raw, vt)
        return 4 <= vl < 200 and vl % 2 == 0 and tl < 4096

    def string_at(q):
        if not (0 < q < n - 4):
            return None
        ln = struct.unpack_from('<I', raw, q)[0]
        if 0 < ln < 200 and q + 4 + ln < n and raw[q + 4 + ln] == 0:
            s = raw[q + 4:q + 4 + ln]
            if all(32 <= c < 127 for c in s):
                return s.decode()
        return None

    def table(p, d, path):
        vt = p - struct.unpack_from('<i', raw, p)[0]
        vl = struct.unpack_from('<H', raw, vt)[0]
        for s in range((vl - 4) // 2):
            o = struct.unpack_from('<H', raw, vt + 4 + 2 * s)[0]
            if not o:
                continue
            a = p + o
            u = struct.unpack_from('<I', raw, a)[0] if a + 4 <= n else 0
            q = a + u
            st = string_at(q)
            key = '%s.%d' % (path, s)
            if st is not None:
                out.append((key, st))
                continue
            if d < maxd and 0 < q < n - 4:
                cnt = struct.unpack_from('<I', raw, q)[0]
                if 0 < cnt < 500 and all(is_tab(q + 4 + 4 * i + struct.unpack_from('<I', raw, q + 4 + 4 * i)[0])
                                         for i in range(min(cnt, 3))):
                    for i in range(cnt):
                        e = q + 4 + 4 * i
                        table(e + struct.unpack_from('<I', raw, e)[0], d + 1, '%s[%d]' % (key, i))
                    continue
                if is_tab(q):
                    table(q, d + 1, key)
                    continue
            out.append((key, (u, round(struct.unpack('<f', struct.pack('<I', u))[0], 4))))

    table(struct.unpack_from('<I', raw, 0)[0], 0, 'r')
    return out


if __name__ == '__main__':
    for k, v in dump(open(sys.argv[1], 'rb').read(), int(sys.argv[2]) if len(sys.argv) > 2 else 6):
        print(k, v)
