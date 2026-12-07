"""XR: look-at off for one ported Pokémon: every .tralk entry's turn limits (lk_entry fields 8-11, as XN_eyes.locked)
set to 0 IN PLACE (inline f32s; no re-encode, because Pokémon .tralk carries slots W24_secondary's codec lacks).
Builds a new layer with a VH-format manifest. Usage: XR_lookat_off.py pm1016_00_00 NAME"""
import hashlib, json, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W24_secondary as S  # noqa: E402

S.SCHEMA['lk_root'].update({5: S.F32, 6: S.F32})
S.SCHEMA['lk_entry'].update({14: S.F32, 15: S.F32, 20: S.F32})   # decode-only, for the check below
STORE = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data')
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')


def field(d, t, slot):
    vt = t - struct.unpack_from('<i', d, t)[0]
    vl = struct.unpack_from('<H', d, vt)[0]
    o = struct.unpack_from('<H', d, vt + 4 + 2 * slot)[0] if 4 + 2 * slot < vl else 0
    return t + o if o else None


def locked(raw):
    d = bytearray(raw)
    root = struct.unpack_from('<I', d, 0)[0]
    v = field(d, root, 4)
    v += struct.unpack_from('<I', d, v)[0]
    n = 0
    for i in range(struct.unpack_from('<I', d, v)[0]):
        a = v + 4 + 4 * i
        t = a + struct.unpack_from('<I', d, a)[0]
        for f in (8, 9, 10, 11):
            p = field(d, t, f)
            if p:
                struct.pack_into('<f', d, p, 0.0)
        n += 1
    out = bytes(d)
    a, b = S.decode(raw, 'lk_root'), S.decode(out, 'lk_root')
    assert all(e.get(f, 0.0) == 0.0 for e in b[4] for f in (8, 9, 10, 11))
    strip = lambda doc: [{k: x for k, x in e.items() if k not in (8, 9, 10, 11)} for e in doc[4]]  # noqa: E731
    assert strip(a) == strip(b) and {k: x for k, x in a.items() if k != 4} == {k: x for k, x in b.items() if k != 4}
    return out, n


if __name__ == '__main__':
    st, name = sys.argv[1], sys.argv[2]
    root = PRIV / name
    assert not root.exists(), root
    raw, n = locked((STORE / st[:6] / st / (st + '_base.tralk')).read_bytes())
    mem = 'ik_pokemon/data/%s/%s/%s_base.tralk' % (st[:6], st, st)
    (root / 'romfs' / mem).parent.mkdir(parents=True)
    (root / 'romfs' / mem).write_bytes(raw)
    (root / (name + '.json')).write_text(json.dumps({'files': {mem: {'bytes': len(raw),
                                         'sha256': hashlib.sha256(raw).hexdigest()}}}, indent=1))
    print(root / (name + '.json'), 'entries zeroed', n)
