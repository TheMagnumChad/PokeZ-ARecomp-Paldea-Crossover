"""W17: lossless reader/writer for the Trinity message pair (.dat lines + AHTB .tbl labels).

Same format in Z-A and Violet. Lines stay as raw UTF-16 units (tags included) so a line copied
from Violet into Z-A is byte-identical after re-encryption. Labels keep their raw 10-byte AHTB
header (Trinity FNV-1a 64, basis ...645, of the label + length), so a copied label hashes exactly as in Violet.
"""
import struct

FNV_OFFSET, FNV_PRIME = 0xCBF29CE484222645, 0x100000001B3


def fnv1a64(text):
    h = FNV_OFFSET
    for b in text.encode('utf-8'):
        h = ((h ^ b) * FNV_PRIME) & 0xFFFFFFFFFFFFFFFF
    return h


def read_dat(data):
    """[(units tuple, flag)]; units include the trailing 0 terminator when present."""
    ns, nl, total, ik, so = struct.unpack_from('<HHIII', data, 0)
    if ns != 1 or ik != 0:
        raise ValueError('not a single-section message file')
    out, key = [], 0x7C89
    for i in range(nl):
        off, ln, flag = struct.unpack_from('<IHH', data, so + 4 + i * 8)
        k, units = key, []
        for j in range(ln):
            units.append(struct.unpack_from('<H', data, so + off + 2 * j)[0] ^ k)
            k = ((k << 3) | (k >> 13)) & 0xFFFF
        out.append((tuple(units), flag))
        key = (key + 0x2983) & 0xFFFF
    return out


def write_dat(lines):
    table, body = bytearray(), bytearray()
    base = 4 + 8 * len(lines)
    key = 0x7C89
    for units, flag in lines:
        k = key
        enc = bytearray()
        for c in units:
            enc += struct.pack('<H', (c ^ k) & 0xFFFF)
            k = ((k << 3) | (k >> 13)) & 0xFFFF
        table += struct.pack('<IHH', base + len(body), len(units), flag)
        body += enc
        while len(body) % 4:
            body += b'\0'
        key = (key + 0x2983) & 0xFFFF
    section = struct.pack('<I', base + len(body)) + table + body
    return struct.pack('<HHIII', 1, len(lines), len(section), 0, 0x10) + section


def read_tbl(data):
    """[label] in line order; raises if a stored hash disagrees with FNV-1a 64 of its label."""
    if data[:4] != b'AHTB':
        raise ValueError('not an AHTB table')
    n = struct.unpack_from('<I', data, 4)[0]
    p, out = 8, []
    for _ in range(n):
        h, ln = struct.unpack_from('<QH', data, p)
        label = data[p + 10:p + 10 + ln].rstrip(b'\0').decode('utf-8')
        if fnv1a64(label) != h:
            raise ValueError(f'label hash mismatch: {label}')
        out.append(label)
        p += 10 + ln
    return out


def write_tbl(labels):
    out = bytearray(b'AHTB' + struct.pack('<I', len(labels)))
    for label in labels:
        raw = label.encode('utf-8') + b'\0'
        out += struct.pack('<QH', fnv1a64(label), len(raw)) + raw
    return bytes(out)


def text(units):
    """Readable rendering for reports (tags as [VAR xxxx(args)])."""
    out, i = [], 0
    while i < len(units):
        c = units[i]
        if c == 0:
            break
        if c == 0x10 and i + 2 < len(units):
            n, cmd = units[i + 1], units[i + 2]
            args = units[i + 3:i + 2 + n]
            out.append('[VAR %04X%s]' % (cmd, '(' + ','.join('%X' % a for a in args) + ')' if args else ''))
            i += 2 + n
            continue
        out.append('\n' if c == 0x0A else chr(c) if 0x20 <= c < 0xD800 or 0xE000 <= c <= 0xFFFD else '[%04X]' % c)
        i += 1
    return ''.join(out)


class Msg:
    """One message file: ordered labels and raw lines."""

    def __init__(self, dat, tbl=None):
        self.lines = read_dat(dat)
        labels = read_tbl(tbl) if tbl else [f'#{i}' for i in range(len(self.lines))] + ['']
        # The table ends with one extra count label (msg_<file>_max) that has no line.
        if len(labels) != len(self.lines) + 1 or not labels[-1].endswith('_max') and tbl:
            raise ValueError('label/line count mismatch')
        self.labels, self.max_label = labels[:-1], labels[-1]
        self.index = {label: i for i, label in enumerate(self.labels)}

    def labels_with_max(self):
        return self.labels + [self.max_label]

    def get(self, label):
        i = self.index.get(label)
        return None if i is None else self.lines[i]

    def text(self, label):
        line = self.get(label)
        return None if line is None else text(line[0])

    def roundtrip_ok(self, dat, tbl):
        return write_dat(self.lines) == dat and (tbl is None or write_tbl(self.labels_with_max()) == tbl)
