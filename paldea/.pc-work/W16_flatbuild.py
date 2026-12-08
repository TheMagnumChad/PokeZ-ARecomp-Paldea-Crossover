"""W16: minimal forward-layout FlatBuffers writer for Z-A wild_single records and catalogue.

Only 4-byte scalars (uint/int/float), strings, vectors of strings/tables and sub-tables are
needed. Layout: root uoffset, then each table as [vtable][table], children appended after and
patched. All offsets point forward (unsigned uoffset); vtables sit just before their table.
The output is checked by decoding with the game's own .bfbs schema (see W16_behavior.py).
"""
import struct


class Table:
    """Ordered fields: slot -> (kind, value). kinds: u32, i32, f32, str, vstr, vi32, tab, vtab."""

    def __init__(self, **slots):
        self.fields = slots  # {'s0': ('u32', 4), ...}


def _pad(buf, align=4):
    while len(buf) % align:
        buf.append(0)


def build(root):
    buf = bytearray(4)
    pending = []  # (field_position, writer)

    def write_table(table):
        items = sorted((int(k[1:]), v) for k, v in table.fields.items() if v is not None and v[1] is not None)
        nslots = (items[-1][0] + 1) if items else 0
        _pad(buf)
        vt_at = len(buf)
        vsize = 4 + 2 * nslots
        tsize = 4 + 4 * len(items)
        buf.extend(b'\0' * vsize)
        _pad(buf)
        t_at = len(buf)
        buf.extend(struct.pack('<i', t_at - vt_at))
        offsets = {}
        for slot, (kind, value) in items:
            pos = len(buf)
            offsets[slot] = pos - t_at
            if kind == 'u32':
                buf.extend(struct.pack('<I', value))
            elif kind == 'i32':
                buf.extend(struct.pack('<i', value))
            elif kind == 'f32':
                buf.extend(struct.pack('<f', value))
            else:
                buf.extend(b'\0\0\0\0')
                pending.append((pos, kind, value))
        struct.pack_into('<HH', buf, vt_at, vsize, tsize)
        for slot, off in offsets.items():
            struct.pack_into('<H', buf, vt_at + 4 + 2 * slot, off)
        return t_at

    def write_string(text):
        _pad(buf)
        at = len(buf)
        raw = text.encode('utf-8')
        buf.extend(struct.pack('<I', len(raw)) + raw + b'\0')
        return at

    def write_vector(kind, items):
        _pad(buf)
        at = len(buf)
        buf.extend(struct.pack('<I', len(items)))
        if kind == 'vi32':
            for item in items:
                buf.extend(struct.pack('<i', item))
            return at
        slots = []
        for _ in items:
            slots.append(len(buf))
            buf.extend(b'\0\0\0\0')
        for slot, item in zip(slots, items):
            target = write_string(item) if kind == 'vstr' else write_table(item)
            struct.pack_into('<I', buf, slot, target - slot)
            flush()
        return at

    def flush():
        while pending:
            pos, kind, value = pending.pop(0)
            if kind == 'str':
                target = write_string(value)
            elif kind == 'tab':
                target = write_table(value)
            elif kind in ('vstr', 'vtab', 'vi32'):
                target = write_vector(kind, value)
            else:
                raise ValueError(kind)
            struct.pack_into('<I', buf, pos, target - pos)

    root_at = write_table(root)
    struct.pack_into('<I', buf, 0, root_at)
    flush()
    _pad(buf)
    return bytes(buf)


def wild_single_db(record):
    """record: {'version', 'aiTags', 'reaction': {...}, 'homerange'} -> WildSingleDB bytes."""
    reaction = record['reaction']
    pokes = reaction.get('pokeReactions') or None
    poke_tables = None if not pokes else [Table(s0=('i32', p['devNo']), s1=('i32', p['formNo']), s2=('i32', p['sexType']),
                                                s3=('i32', p['viewingHateReason']), s4=('i32', p['hearingHateReason']))
                                          for p in pokes]
    react = Table(s0=('f32', reaction['viewingHorizontalAngle']), s1=('f32', reaction['viewingVerticalAngle']),
                  s2=('f32', reaction['viewingRange']), s3=('f32', reaction['hearingRange']),
                  s4=('vtab', poke_tables))
    single = Table(s0=('u32', record['version']), s1=('vstr', record['aiTags'] or None), s2=('tab', react),
                   s3=('f32', record['homerange']))
    return build(Table(s0=('vtab', [single])))


def catalogue(stems):
    return build(Table(s0=('vstr', list(stems))))


def chara_anime_db(record):
    """record: {'ground': [int], 'water': [int], 'sky': [int]} -> CharaAnimeDB bytes."""
    anime = Table(s0=('vi32', list(record['ground'])), s1=('vi32', list(record['water'])),
                  s2=('vi32', list(record['sky'])))
    return build(Table(s0=('vtab', [anime])))
