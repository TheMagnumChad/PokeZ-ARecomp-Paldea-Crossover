"""VY: count blend seams in a ground tile: a vertex position where triangles of different layer pairs give different
layer weights (pair material p1_tl_AA_BB, weight(BB) = vertex colour slot 0, weight(AA) = 1 - it). A seam with no layer
common to every pair at that vertex is a 3-layer corner (hard by construction). Usage: VY_ground_seams.py ROOT TILE"""
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np
import W4_ground_blend as G
from W4_area_visible import folder


def seams(root, tile, tol=0.02):
    w = defaultdict(dict)
    for k in range(16):
        msh = Path(root) / 'field_graphic/p1' / folder(tile, k).name / 'a_sch_studio01.trmsh'
        if not msh.exists():
            continue
        m = G.fb_read(msh.read_bytes(), 'trmsh')
        bf = G.fb_read(msh.with_suffix('.trmbf').read_bytes(), 'trmbf')
        for me, buf in zip(m['Meshes'], bf['TRMeshBuffers']):
            d = me['vertexDeclaration'][0]; st = d['vertexElementSizes'][0]['elementSize']
            col = [e for e in d['vertexElements'] if e['vertexUsage'] == 'COLOR'][0]
            v = np.frombuffer(bytes(buf['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, st)
            pos = np.round(v[:, :12].copy().view('<f4').reshape(-1, 3), 2)
            o = col['vertexElementOffset']
            r = v[:, o:o + 4].copy().view('<f4')[:, 0] if 'FLOAT' in col['vertexFormat'] and '32' in col['vertexFormat'] else v[:, o] / 255.0
            idx = np.frombuffer(bytes(buf['IndexBuffer'][0]['Bytes']), '<u2'); off = 0
            for p in me['meshParts']:
                at = p.get('indexOffset', off); n = p['indexCount']; off = at + n
                a, b = p['MaterialName'].split('_')[-2:]
                for i in np.unique(idx[at:at + n]):
                    w[tuple(pos[i])][(a, b)] = float(r[i])
    seam = three = 0
    for key, pairs in w.items():
        if len(pairs) < 2:
            continue
        lw = [defaultdict(float, {a: 1 - r, b: r}) if a != b else defaultdict(float, {a: 1.0}) for (a, b), r in pairs.items()]
        layers = set().union(*lw)
        if any(abs(x[l] - lw[0][l]) > tol for x in lw for l in layers):
            seam += 1
            if not set.intersection(*[set(p) for p in pairs]):
                three += 1
    return len(w), seam, three


if __name__ == '__main__':
    print(sys.argv[2], 'vertices %d seams %d three-layer %d' % seams(sys.argv[1], sys.argv[2]))
