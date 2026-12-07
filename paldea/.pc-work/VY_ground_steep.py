"""VY: layer pairs on STEEP ground triangles (normal y < 0.6) per tile, for two grounds (e.g. store vs vy49), and the
mean albedo of each layer texture weight. Usage: VY_ground_steep.py ROOT_A ROOT_B TILE..."""
import sys
from collections import Counter
from pathlib import Path
import numpy as np
import W4_ground_blend as G
from W4_area_visible import folder


def steep(root, tile):
    c, tex = Counter(), {}
    for k in range(16):
        msh = Path(root) / 'field_graphic/p1' / folder(tile, k).name / 'a_sch_studio01.trmsh'
        if not msh.exists():
            continue
        m = G.fb_read(msh.read_bytes(), 'trmsh'); bf = G.fb_read(msh.with_suffix('.trmbf').read_bytes(), 'trmbf')
        for mt in G.fb_read(msh.with_suffix('.trmtr').read_bytes(), 'trmtr')['Materials'] if msh.with_suffix('.trmtr').exists() else []:
            tex[mt['Name']] = [t['File'].split('/')[-1] for t in mt['Textures'] if 'BaseColor' in t['Name']]
        for me, buf in zip(m['Meshes'], bf['TRMeshBuffers']):
            st = me['vertexDeclaration'][0]['vertexElementSizes'][0]['elementSize']
            v = np.frombuffer(bytes(buf['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, st)
            pos = v[:, :12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
            idx = np.frombuffer(bytes(buf['IndexBuffer'][0]['Bytes']), '<u2').astype(np.int64); off = 0
            for p in me['meshParts']:
                at = p.get('indexOffset', off); n = p['indexCount']; off = at + n
                t = idx[at:at + n].reshape(-1, 3); a, b, cc = pos[t[:, 0]], pos[t[:, 1]], pos[t[:, 2]]
                nr = np.cross(b - a, cc - a); ny = np.abs(nr[:, 1]) / (np.linalg.norm(nr, axis=1) + 1e-12)
                c[p['MaterialName']] += int((ny < 0.6).sum())
    return c, tex


if __name__ == '__main__':
    for tile in sys.argv[3:]:
        for root in sys.argv[1:3]:
            c, tex = steep(root, tile)
            print(tile, Path(root).parent.name[:22], 'steep tris', sum(c.values()), [(k, n, tex.get(k, ['?'])) for k, n in c.most_common(4)])
