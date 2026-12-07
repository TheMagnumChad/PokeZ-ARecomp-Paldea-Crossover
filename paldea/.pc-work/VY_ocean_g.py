"""VY: open-sea vertex-colour test (vy30-ocean). Question: why does p1_wrld_ocean draw with no depth tint?

Static evidence (inference where marked):
 - Not loading/culling: the ocean's 4 files are read (82t romfs-reads) and its scene object is in the always-loaded
   p1_wrld_wtr; the plane is only 27 m above the floor, far clipping would cut it in a line, not empty it.
 - Not the material row: the ocean uses objects_un_sea01_water01, byte-for-byte the same Water row as every tile's
   near-shore water, which does draw teal.
 - The difference is the vertex colour. Water has EnableVertexAlpha + EnableVertexAnimationMask, and SV paints its
   water meshes per vertex: near-shore tile water carries (255,0,255) and (0,0,0) (G = 0), while the tiles' open-sea
   edges and the whole ocean plane are (255,255,255) (ocean mean 251,249,251). The teal band ends at the tile edge
   vertices, i.e. where G goes to 255 (inference: G = 255 selects SV's open-sea shading, which Z-A's Water shader does
   not have, so only the refraction is left: sky in 82f, the fogged floor in 82t).
Test layer: G set to 0 on every vertex of the objects_un_sea01_water01 meshes (ocean plane + the 97 tile waters), R/B/A
and everything else unchanged. If G is the switch, the open sea draws teal like the shore band, with no seam (one
material, one G everywhere). If nothing changes, G is not it (then: R/B, or the shader's depth input).
Usage: VY_ocean_g.py OUT_DIR | --check
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np

import W4_ground_blend as G
from VY_surface_first import SRC

MAT = 'objects_un_sea01_water01'
ROOT = Path(SRC) / 'field_graphic/p1'


def edit(msh_path):
    msh = G.fb_read(msh_path.read_bytes(), 'trmsh')
    bf_path = msh_path.with_suffix('.trmbf')
    bf = G.fb_read(bf_path.read_bytes(), 'trmbf')
    n = 0
    for me, buf in zip(msh['Meshes'], bf['TRMeshBuffers']):
        if [p['MaterialName'] for p in me['meshParts']] != [MAT]:
            continue
        els = me['vertexDeclaration'][0]['vertexElements']
        col = [e for e in els if e['vertexUsage'] == 'COLOR']
        assert len(col) == 1 and col[0]['vertexFormat'] == 'R8_G8_B8_A8_UNSIGNED_NORMALIZED', me['Name']
        off = col[0].get('vertexElementOffset', 0)
        vb = bytearray(buf['VertexBuffer'][0]['Bytes'])
        stride = 40
        assert off == 36 and len(vb) % stride == 0, (me['Name'], off, len(vb))
        a = np.frombuffer(vb, np.uint8).reshape(-1, stride).copy()
        n += int((a[:, off + 1] != 0).sum())
        a[:, off + 1] = 0
        buf['VertexBuffer'][0]['Bytes'] = list(a.tobytes())
    return (bf_path, G.fb_write(bf, 'trmbf'), n) if n else None


def files():
    out, changed = {}, 0
    for d in sorted(ROOT.glob('p1_wrld_w*')):
        for m in d.glob('*.trmsh'):
            r = edit(m)
            if r:
                p, body, n = r
                out[p.relative_to(Path(SRC)).as_posix()] = body; changed += n
    return out, changed


if __name__ == '__main__':
    f, n = files()
    print(len(f), 'files,', n, 'vertices G -> 0')
    if sys.argv[1:] in ([], ['--check']):
        sys.exit()
    root = Path(sys.argv[1]); assert not root.exists(); rows = {}
    for rel, body in f.items():
        d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
        rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    (root / 'vy30-ocean.json').write_text(json.dumps({'src': 'VY_ocean_g.py', 'files': rows}, indent=1))
    print(root / 'vy30-ocean.json')
