"""XN: SV face parts that never draw in Z-A. Nemona's LOD0 eyebrow, eyelash_m2/m3, tooth and tongue meshes carry
TRMesh.VisibilityShapes (slot 11: SV expression-dependent visibility); 0 of 493 stock Z-A character meshes do, and
exactly those parts are missing in close-ups (vhn-67t f15700: no lashes or brows; LOD1/2 meshes carry none).
Fix: mark slot 11 absent in every vtable a mesh uses (vtable offset -> 0); every other byte is kept, the old vectors
become unreferenced. Empty and absent VisibilityShapes mean the same (no shapes).
    XN_vis.py build <src .trmsh> <romfs member> <name>   -> private/<name> (+ <name>.json, VH_EXTRA form)"""
import hashlib, json, struct, sys
from pathlib import Path

sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
from za_trinity import Table  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SLOT = 11


def strip(raw):
    b = bytearray(raw)
    meshes = Table.root(raw).tables(1)
    hit = [m.string(0) for m in meshes if m.has(SLOT) and m.tables(SLOT)]
    for vt in {m.vt for m in meshes}:
        vlen = struct.unpack_from('<H', b, vt)[0]
        if 4 + 2 * SLOT < vlen:
            struct.pack_into('<H', b, vt + 4 + 2 * SLOT, 0)
    out = bytes(b)
    after = Table.root(out).tables(1)
    assert all(not m.has(SLOT) for m in after)
    assert [m.string(0) for m in after] == [m.string(0) for m in meshes]
    for a, m in zip(after, meshes):                          # every other field reads back the same
        for s in (0, 2, 4, 10, 12, 14):
            assert a.off(s) == m.off(s), (m.string(0), s)
    return out, hit


if __name__ == '__main__':
    assert sys.argv[1:2] == ['build'] and len(sys.argv) == 5, __doc__
    src, member, name = Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    root = PRIV / name
    assert not root.exists(), root
    out, hit = strip(src.read_bytes())
    dst = root / 'romfs' / member
    dst.parent.mkdir(parents=True)
    dst.write_bytes(out)
    (root / f'{name}.json').write_text(json.dumps({'source': str(src), 'stripped': hit, 'files': {member: {
        'bytes': len(out), 'sha256': hashlib.sha256(out).hexdigest()}}}, indent=1), encoding='utf-8')
    print(root / f'{name}.json', hit)
