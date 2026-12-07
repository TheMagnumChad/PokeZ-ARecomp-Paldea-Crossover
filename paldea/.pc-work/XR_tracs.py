"""XR: read Pokémon animation graphs (.tracs/.tracr) and joint tables (.tracl) with TRACS_io's reader, adding the
slots the Pokémon graphs use that the player graph (TRACS_io's source) does not. Unknown slots are typed by probing
(string / string vector / table vector / table / scalar) and reported, so the schema can be pinned per file.
Read-only.
  XR_tracs.py states <file.tracs> [filter]       state path, clip, transitions (target <- conditions)
  XR_tracs.py tree <file> [Root|RRoot|Auto] [depth]
  XR_tracs.py unknown <file> [root]              unknown slots seen: type.slot -> probed kind, count"""
import struct
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import TRACS_io as J  # noqa: E402

SEEN = Counter()


class R(J.Reader):
    """TRACS_io.Reader that probes unknown slots and does not insist on full byte coverage."""

    def probe(self, a):
        try:                                       # offset-typed?
            t = self.ref(a)
        except ValueError:
            return 'u32', self.u32(a)
        for kind in ('str', 'vstr', 'vtab', 'tab'):
            try:
                if kind == 'str':
                    v = self.string(t)
                    if v and v.isprintable():
                        return kind, v
                elif kind == 'vstr':
                    n = self.u32(t)
                    if 0 < n < 5000:
                        return kind, self.vector(t, self.string)
                elif kind == 'vtab':
                    n = self.u32(t)
                    if 0 < n < 5000:
                        return kind, self.vector(t, lambda x: self.table(x, 'Auto'))
                else:
                    return kind, self.table(t, 'Auto')
            except Exception:  # noqa: BLE001 - try the next reading
                continue
        return 'u32', self.u32(a)

    def table(self, t, type_):
        vt = t - struct.unpack_from('<i', self.d, t)[0]
        vsize, tsize = struct.unpack_from('<HH', self.d, vt)
        if not (4 <= vsize < 512 and vsize % 2 == 0):
            raise ValueError('bad vtable @%#x' % t)
        slots = [struct.unpack_from('<H', self.d, vt + 4 + 2 * i)[0] for i in range((vsize - 4) // 2)]
        schema = J.SCHEMA.get(type_, {})
        out = J.T(type_)
        known = {k: v for k, v in schema.items()}
        for slot, off in enumerate(slots):
            if not off:
                continue
            a = t + off
            if slot not in known:
                kind, val = self.probe(a)
                SEEN['%s.%d:%s' % (type_, slot, kind)] += 1
                out.f[slot] = val
                continue
            sub = J.T(type_, {})
            J.SCHEMA['_one'] = {0: known[slot]}
            # reuse the parent reader for one known slot: build a tiny vtable-free read
            kind = known[slot]
            if kind in J.SCALAR:
                fmt, _ = J.SCALAR[kind]
                out.f[slot] = J.F32(self.u32(a)) if kind == 'f32' else struct.unpack_from(fmt, self.d, a)[0]
            elif kind == 'str':
                out.f[slot] = self.string(self.ref(a))
            elif kind == 'vstr':
                out.f[slot] = self.vector(self.ref(a), self.string)
            elif kind[0] == 'tab':
                out.f[slot] = self.table(self.ref(a), kind[1])
            elif kind[0] == 'vraw':
                v = self.ref(a)
                out.f[slot] = (self.u32(v), self.d[v + 4:v + 4 + self.u32(v) * kind[1]])
            elif kind[0] == 'vtab':
                out.f[slot] = self.vector(self.ref(a), lambda x, k=kind[1]: self.table(x, k))
            elif kind[0] == 'union':
                tag_off = slots[kind[1]] if kind[1] < len(slots) else 0
                tag = self.d[t + tag_off] if tag_off else 0
                name = '%s%d' % (kind[2], tag)
                out.f[slot] = self.table(self.ref(a), name)
            del sub
        return out

    def mark(self, a, n):
        if a < 0 or a + n > self.n:
            raise ValueError('object out of range @%#x+%d' % (a, n))


def load(path, root='Root'):
    r = R(Path(path).read_bytes())
    return r.table(r.u32(0), root)


def fmt(v, depth=0, maxd=8):
    if isinstance(v, J.T):
        if depth >= maxd:
            return '{%s…}' % v.type
        return '{' + ', '.join('%d:%s' % (k, fmt(x, depth + 1, maxd)) for k, x in sorted(v.f.items())) + '}'
    if isinstance(v, list):
        if len(v) > 12 and all(isinstance(x, str) for x in v):
            return '[%d str: %s …]' % (len(v), ' '.join(v[:12]))
        return '[' + ', '.join(fmt(x, depth + 1, maxd) for x in v) + ']'
    if isinstance(v, float):
        return '%.4g' % v
    return repr(v)


def conds(tr):
    out = []
    for c in tr.f.get(6, []):
        val = c.f.get(3)
        v = val.f.get(0, 0) if isinstance(val, J.T) else val
        out.append('%s%s%s' % (c.f.get(0), {4: '==', 3: '!=', 0: '>', 1: '<', 2: '>=', 5: '<='}.get(c.f.get(1), '?%s' % c.f.get(1)),
                               round(v, 3) if isinstance(v, float) else v))
    return out


def states(path, filt=''):
    root = load(path)
    for layer in J.layers(root):
        for s in J.states(layer.f[1]):
            name = s.f.get(0, '')
            if filt and filt not in name:
                continue
            clip = s.f[3].f[0].f.get(0) if 3 in s.f and isinstance(s.f[3], J.T) and 0 in s.f[3].f and isinstance(s.f[3].f[0], J.T) else '-'
            extra = {k: v for k, v in s.f.items() if k not in (0, 1, 3, 4, 5)}
            print('[%s] %s k%s clip=%s %s' % (layer.f.get(0), name, s.f.get(1, 0), clip,
                                            fmt(extra, maxd=3)[:200] if extra else ''))
            for tr in s.f.get(4, []):
                print('      -> %s  if %s  %s' % (tr.f.get(0), ' & '.join(conds(tr)),
                                                 fmt({k: v for k, v in tr.f.items() if k in (2, 3, 4, 11, 17)}, maxd=2)[:160]))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'states':
        states(a[1], a[2] if len(a) > 2 else '')
    elif a[0] in ('tree', 'unknown'):
        root = load(a[1], a[2] if len(a) > 2 else 'Root')
        if a[0] == 'tree':
            print(fmt(root, maxd=int(a[3]) if len(a) > 3 else 6)[:20000])
        for k, n in sorted(SEEN.items()):
            print('unknown', k, n)
