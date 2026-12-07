"""W10C: extract Z-A wardrobe model closures (model, meshes, buffers, materials, textures) into a private work root."""
import json, sys
from pathlib import Path, PurePosixPath
from posixpath import normpath
sys.path.insert(0, str(Path(__file__).resolve().parent))
import AE_player_fit as ae

ROOT = ae.PRIVATE / 'w10/W10C/za-root'


def closure(stem, budget, extra_mats=('_00', '_01', '_02', '_03')):
    folder = str(PurePosixPath(stem).parent)
    got = {}
    mdl = ae.za_members([stem + '.trmdl'], budget)
    got.update(mdl)
    root = ae.data_root(mdl[stem + '.trmdl'], budget)
    meshes = ae.strings(ae.child_rows(root, 1), 0)
    mats = ae.references(root, 3)
    want = [folder + '/' + m for m in meshes]
    for p in [stem + '.trmmt']:
        try:
            got.update(ae.za_members([p], budget))
        except ValueError:
            pass
    if stem + '.trmmt' in got:
        for mode in ae.child_rows(ae.data_root(got[stem + '.trmmt'], budget), 2):
            mats += ae.references(mode, 1)
    got.update(ae.za_members(sorted(set(want + [folder + '/' + m for m in mats])), budget))
    for m in meshes:
        mr = ae.data_root(got[folder + '/' + m], budget)
        buf = folder + '/' + ae.direct_strings(mr)[2]
        got.update(ae.za_members([buf], budget))
    tex = set()
    for m in set(mats):
        for b in ae.material_links(got[folder + '/' + m], budget)['typed_texture_bindings']:
            tex.add(normpath(folder + '/' + b['literal']))
    have = {}
    for t in sorted(tex):
        try:
            have.update(ae.za_members([t], budget))
        except ValueError as e:
            print('missing', t, e)
    got.update(have)
    return got


def main(stems):
    budget = ae._Budget()
    for stem in stems:
        files = closure(stem, budget)
        for path, raw in files.items():
            out = ROOT / path
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(raw)
        print(stem, len(files), sum(map(len, files.values())), flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
