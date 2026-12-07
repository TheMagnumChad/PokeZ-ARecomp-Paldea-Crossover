"""XR: strict .tracl (animation layer / joint table) codec on TRACS_io's reader+builder. Schema pinned on all 339
stock Z-A Pokémon tables: every byte parsed; rebuild is field-identical (TRACS_io's builder does not share the one
small vector stock files share between layers, so files come back 8-32 bytes longer).
  LRoot {0 LTop}   LTop {0 [LLayer], 1 LGroups (Base-layer node set), 2 [str] (every node, skeleton order)}
  LLayer {0 u8, 1 name, 2 LGroups (mask), 7 [u32 x n]}      LGroups {0 joints LNames, 1 meshes LNames,
  2 LMats (material params), 3 LNames}   LNames {0 u16 flags, 1 [LName {0 str}]}   LMats {0 u16, 1 [LMat]}
  LMat {0 material name, 1 LNames, 2 LNames}
Usage: XR_tracl_codec.py check [file ...]   (default: every stock za-root table)"""
import glob, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import TRACS_io as J  # noqa: E402

J.SCALAR['u16'] = ('<H', 2)
J.SCHEMA.update({
    'LRoot': {0: ('tab', 'LTop')}, 'LTop': {0: ('vtab', 'LLayer'), 1: ('tab', 'LGroups'), 2: 'vstr'},
    'LLayer': {0: 'u8', 1: 'str', 2: ('tab', 'LGroups'), 7: ('vraw', 4, 4)},
    'LGroups': {0: ('tab', 'LNames'), 1: ('tab', 'LNames'), 2: ('tab', 'LMats'), 3: ('tab', 'LNames')},
    'LNames': {0: 'u16', 1: ('vtab', 'LName')}, 'LName': {0: 'str'},
    'LMats': {0: 'u16', 1: ('vtab', 'LMat')}, 'LMat': {0: 'str', 1: ('tab', 'LNames'), 2: ('tab', 'LNames')}})
ZA = 'D:/Games/Paldea/pc-agent-20261114/private/w12/za-root/ik_pokemon/data/'


def load(raw):
    return J.load(raw, 'LRoot')


def dump(root):
    return J.dump(root)


def plain(t):
    if isinstance(t, J.T):
        return (t.type, {k: plain(v) for k, v in sorted(t.f.items())})
    if isinstance(t, list):
        return [plain(x) for x in t]
    return t


def names(lnames):
    return [n.f.get(0) for n in lnames.f.get(1, [])] if isinstance(lnames, J.T) else []


if __name__ == '__main__':
    files = sys.argv[2:] or sorted(glob.glob(ZA + 'pm*/pm*_00_00/pm*_00_00_base.tracl'))
    ok = bad = 0
    for p in files:
        raw = Path(p).read_bytes()
        a = load(raw)
        if plain(load(dump(a))) == plain(a):
            ok += 1
        else:
            bad += 1
    print('field-identical round trip', ok, 'of', ok + bad)
