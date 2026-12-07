"""XR15: builder for xr-quaxly-head-02b (made by hand in R12): the cfg layer's .tralk with ONLY the chosen look-at
entries' turn limits (lk_entry fields 8-11) set to 0, in place (XR_lookat_off's method, per entry instead of all).
head-02b = xr-w12-cfg-02's pm1016_00_00_base.tralk with entry 0 (the head; vector order, last in the file) off.
Usage: XR_head_lookat.py BASE_LAYER FOLDER ENTRIES NAME      e.g. xr-w12-cfg-02 pm1016_00_00 0 xr-quaxly-head-02b
       XR_head_lookat.py check   rebuild head-02b under a check name, byte-compare, delete"""
import hashlib, json, shutil, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from XR_lookat_off import PRIV, field  # noqa: E402


def off(raw, entries):
    d = bytearray(raw)
    root = struct.unpack_from('<I', d, 0)[0]
    v = field(d, root, 4)
    v += struct.unpack_from('<I', d, v)[0]
    for i in entries:
        a = v + 4 + 4 * i
        t = a + struct.unpack_from('<I', d, a)[0]
        for f in (8, 9, 10, 11):
            p = field(d, t, f)
            if p:
                struct.pack_into('<f', d, p, 0.0)
    return bytes(d)


def build(base, st, entries, name):
    out = PRIV / name
    assert not out.exists(), out
    mem = f'ik_pokemon/data/{st[:6]}/{st}/{st}_base.tralk'
    raw = off((PRIV / base / 'romfs' / mem).read_bytes(), [int(x) for x in entries.split(',')])
    (out / 'romfs' / mem).parent.mkdir(parents=True)
    (out / 'romfs' / mem).write_bytes(raw)
    (out / f'{name}.json').write_text(json.dumps({'source': 'XR_head_lookat.py', 'base': base, 'entries_off': entries,
                                                  'files': {mem: {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}}}, indent=1))
    return out / 'romfs' / mem


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['check']:
        p = build('xr-w12-cfg-02', 'pm1016_00_00', '0', 'xr-quaxly-head-xwchk')
        ref = PRIV / 'xr-quaxly-head-02b/romfs' / p.relative_to(PRIV / 'xr-quaxly-head-xwchk/romfs')
        print('head-02b byte-identical:', p.read_bytes() == ref.read_bytes())
        from XR_w12_postset2 import unview
        unview(PRIV / 'xr-quaxly-head-xwchk')
    else:
        print(build(*a))
