"""XP: which joints Nemona's lowerbody vertices are skinned to, per region (shoes y<0.15 L/R, shorts 0.55-0.95 L/R)."""
import numpy as np, collections, sys
import W4_ground_blend as G
from VY_nemona_proof import REL
M = 'ik_chara/model_uq/tr4003_00_friendxx/tr4003_00'
sk = G.fb_read((REL / (M + '.trskl')).read_bytes(), 'trskl'); jn = {n.get('JointInfoIndex', -1): n['Name'] for n in sk['TransformNodes']}
hel = {h['Output']: h for h in sk['HelperBones']}
for lod in ('', '_lod1'):
    m = G.fb_read((REL / (M + lod + '.trmsh')).read_bytes(), 'trmsh'); b = G.fb_read((REL / (M + lod + '.trmbf')).read_bytes(), 'trmbf')
    k = [i for i, x in enumerate(m['Meshes']) if x['Name'] == 'lowerbody_mesh_shape'][0]
    mesh, buf = m['Meshes'][k], b['TRMeshBuffers'][k]; d = mesh['vertexDeclaration'][0]; st = d['vertexElementSizes'][0]['elementSize']
    off = {e['vertexUsage']: e.get('vertexElementOffset', 0) for e in d['vertexElements']}
    raw = np.frombuffer(bytes(buf['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, st)
    pos = np.ascontiguousarray(raw[:, off['POSITION']:off['POSITION'] + 12]).view('<f4')
    idx = raw[:, off['BLEND_INDEX']:off['BLEND_INDEX'] + 4].astype(int)
    w = np.ascontiguousarray(raw[:, off['BLEND_WEIGHTS']:off['BLEND_WEIGHTS'] + 8]).view('<u2').astype(float)
    for name, sel in (('shoes L', (pos[:, 1] < .15) & (pos[:, 0] > 0)), ('shoes R', (pos[:, 1] < .15) & (pos[:, 0] < 0)),
                      ('shorts x>0', (pos[:, 1] > .55) & (pos[:, 1] < .95) & (pos[:, 0] > 0)), ('shorts x<0', (pos[:, 1] > .55) & (pos[:, 1] < .95) & (pos[:, 0] < 0))):
        c = collections.Counter()
        for i, ww in zip(idx[sel], w[sel]):
            for j, x in zip(i, ww):
                if x: c[jn[j]] += x / ww.sum()
        tot = sum(c.values())
        print(lod or 'lod0', f'{name:10s} verts {int(sel.sum()):4d}', [(j + ('*' if j in hel else ''), round(v / tot, 2)) for j, v in c.most_common(5)])
print('helpers (*):', {o: (h['Target'], h['Reference']) for o, h in hel.items() if 'leg' in o or 'foot' in o})
