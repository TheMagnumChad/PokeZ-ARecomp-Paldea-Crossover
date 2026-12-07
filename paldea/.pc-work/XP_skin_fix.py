"""XP: Nemona (tr4003_00 slot) LOD0 meshes reshaped to the stock Z-A layout.  Static build of new overlay layers.
Findings (XP_skin.py / XP_streams.py / XP_stock_streams.py): eyebrow, tooth, tongue, eyelash_m2/m3 carry SV expression
shapes = 9-17 extra vertex declarations + vertex buffers (28-byte pos/normal/tangent, NO blend index/weights) plus
VisibilityShapes; 0 of 152 stock Z-A meshes have more than one stream.  lens_mesh weights every vertex to joint 7 (head)
but its boneWeight table lists only 18/13 (eye highlights); every stock mesh lists all joints its vertices use.
  xp-skin-01 : the 5 meshes keep declaration/buffer 0 only, VisibilityShapes empty      (trmsh + trmbf)
  xp-skin-02 : xp-skin-01 + lens boneWeight table = the joints its vertices use          (trmsh + trmbf)
Usage: XP_skin_fix.py build | --check
"""
import hashlib, json, sys
from pathlib import Path
import W4_ground_blend as G

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SRC = PRIV / 'w24/chars3g-rel-03/tr0040_friend-tr0040_00/romfs'
MEM = 'ik_chara/model_uq/tr4003_00_friendxx/tr4003_00.'
SHAPED = ('eyebrow_mesh_shape', 'tooth_mesh_shape', 'tongue_mesh_shape', 'eyelash_m2_mesh_shape', 'eyelash_m3_mesh_shape')


def fixed(lens):
    m = G.fb_read((SRC / (MEM + 'trmsh')).read_bytes(), 'trmsh')
    b = G.fb_read((SRC / (MEM + 'trmbf')).read_bytes(), 'trmbf')
    for mesh, buf in zip(m['Meshes'], b['TRMeshBuffers']):
        if mesh['Name'] in SHAPED:
            assert all(p['vertexDeclarationIndex'] == 0 for p in mesh['meshParts'])
            mesh['vertexDeclaration'] = mesh['vertexDeclaration'][:1]
            mesh['VisibilityShapes'] = []
            buf['VertexBuffer'] = buf['VertexBuffer'][:1]
        if lens and mesh['Name'] == 'lens_mesh_shape':
            assert [w['RigIndex'] for w in mesh['boneWeight']] == [18, 13], mesh['boneWeight']
            mesh['boneWeight'] = [{'RigIndex': 7, 'RigWeight': 132.0}]   # 132 verts all on joint 7; RigWeight tracks vertex count elsewhere (face2 20/20)
    return G.fb_write(m, 'trmsh'), G.fb_write(b, 'trmbf')


def check(msh, mbf, lens):
    m, b = G.fb_read(msh, 'trmsh'), G.fb_read(mbf, 'trmbf')
    o = G.fb_read((SRC / (MEM + 'trmbf')).read_bytes(), 'trmbf')
    om = G.fb_read((SRC / (MEM + 'trmsh')).read_bytes(), 'trmsh')
    assert len(m['Meshes']) == len(om['Meshes']) == len(b['TRMeshBuffers']) == 17
    for x, y, bx, by in zip(m['Meshes'], om['Meshes'], b['TRMeshBuffers'], o['TRMeshBuffers']):
        assert len(x['vertexDeclaration']) == len(bx['VertexBuffer']) == 1, x['Name']
        assert bx['VertexBuffer'][0] == by['VertexBuffer'][0] and bx['IndexBuffer'] == by['IndexBuffer'], x['Name']
        for k in y:
            if k in ('vertexDeclaration', 'VisibilityShapes') or (lens and x['Name'] == 'lens_mesh_shape' and k == 'boneWeight'):
                continue
            assert x.get(k) == y[k], (x['Name'], k)
        assert x['vertexDeclaration'][0] == y['vertexDeclaration'][0]
    return True


def main(a):
    if a == ['--check']:
        for name, lens in (('xp-skin-01', False), ('xp-skin-02', True)):
            r = PRIV / name / 'romfs'
            print(name, check((r / (MEM + 'trmsh')).read_bytes(), (r / (MEM + 'trmbf')).read_bytes(), lens))
        return
    assert a == ['build'], __doc__
    for name, lens in (('xp-skin-01', False), ('xp-skin-02', True)):
        root = PRIV / name
        assert not root.exists(), root
        msh, mbf = fixed(lens)
        check(msh, mbf, lens)
        files = {}
        for ext, raw in (('trmsh', msh), ('trmbf', mbf)):
            dst = root / 'romfs' / (MEM + ext)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(raw)
            files[MEM + ext] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        (root / f'{name}.json').write_text(json.dumps({'source': str(SRC), 'reshaped': list(SHAPED),
                                                      'lens_table': lens, 'files': files}, indent=1), encoding='utf-8')
        print(root / f'{name}.json')


if __name__ == '__main__':
    main(sys.argv[1:])
