"""VY: vy54-ground-tile-02 = vy54-ground-tile with no EMPTY model. 85c2 and 85c3 stall on the travel load right after reading
vy54's empty sub-mesh models (trmsh 60 B 'Meshes: []', trmbf 24 B 'TRMeshBuffers: []'): reads stop, Nemona never loads.
Each of the 15 empty sub-mesh models per tile becomes ONE degenerate mesh: 3 copies of one ground vertex (zero-area
triangle, rasterises nothing), index 0,0,0, the sub's own vy49 vertex declaration and first material name (present in
that sub's own .trmtr, which vy54 leaves in place). Cost: 15 trivial draws per tile (still far below vy49's merged parts).
Everything else is hard-linked from vy54 (same paths), so vy56 still layers on top unchanged.
Usage: VY_ground_tile02.py OUT     (e.g. private/vy54-ground-tile-02)
"""
import hashlib, json, os, sys
from pathlib import Path

import numpy as np

import W4_ground_blend as G

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
VY54, VY49 = P / 'vy54-ground-tile/romfs', P / 'vy49-ground-parts/romfs'


def degenerate(sub):
    msh = G.fb_read((VY49 / sub / 'a_sch_studio01.trmsh').read_bytes(), 'trmsh')['Meshes'][0]
    buf = G.fb_read((VY49 / sub / 'a_sch_studio01.trmbf').read_bytes(), 'trmbf')['TRMeshBuffers'][0]
    v = np.frombuffer(bytes(buf['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, G.STRIDE)[:1]
    p = v[0, :12].copy().view('<f4').astype(float); v3 = {'X': p[0], 'Y': p[1], 'Z': p[2]}
    mesh = {'Name': 'um_ground_degenerate_shape', 'boundingBox': {'MinBound': v3, 'MaxBound': v3}, 'IndexType': 'SHORT',
            'vertexDeclaration': msh['vertexDeclaration'],
            'meshParts': [{'indexCount': 3, 'MaterialName': msh['meshParts'][0]['MaterialName'], 'vertexDeclarationIndex': 0}],
            'clipSphere': {**v3, 'Radius': 0.01}, 'boneWeight': [], 'VisibilityShapes': [], 'Field_12': '', 'MorphShapes': []}
    b = {'IndexBuffer': [{'Bytes': list(np.zeros(3, '<u2').tobytes())}], 'VertexBuffer': [{'Bytes': list(np.repeat(v, 3, 0).tobytes())}],
         'MorphTargets': []}
    return (G.fb_write({'Meshes': [mesh], 'bufferFilePath': 'a_sch_studio01.trmbf'}, 'trmsh'),
            G.fb_write({'TRMeshBuffers': [b]}, 'trmbf'))


def main(out):
    root = Path(out); assert not root.exists(), root
    rows = {}
    empty = {f.parent.relative_to(VY54).as_posix() for f in VY54.rglob('a_sch_studio01.trmsh')
             if not G.fb_read(f.read_bytes(), 'trmsh')['Meshes']}
    for f in sorted(VY54.rglob('*')):                              # hard links never get written to (no edit of vy54)
        rel = f.relative_to(VY54).as_posix()
        if f.is_file() and not (Path(rel).parent.as_posix() in empty and f.suffix in ('.trmsh', '.trmbf')):
            d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); os.link(f, d)
    for sub in sorted(empty):
        msh, bf = degenerate(sub); d = root / 'romfs' / sub; d.mkdir(parents=True, exist_ok=True)
        (d / 'a_sch_studio01.trmsh').write_bytes(msh); (d / 'a_sch_studio01.trmbf').write_bytes(bf)
        assert G.fb_read(msh, 'trmsh')['Meshes'][0]['meshParts'][0]['indexCount'] == 3
    fixed = len(empty)
    for d in sorted((root / 'romfs').rglob('*')):
        if d.is_file():
            b = d.read_bytes(); rows[d.relative_to(root / 'romfs').as_posix()] = {'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}
    (root / f'{root.name}.json').write_text(json.dumps({'src': 'VY_ground_tile02.py (vy54 + degenerate meshes for empty subs)',
                                                       'native_verified': False, 'files': rows}, indent=1))
    print(fixed, 'empty sub-mesh models replaced;', len(rows), 'files')


if __name__ == '__main__':
    main(sys.argv[1])
