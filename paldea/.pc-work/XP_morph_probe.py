"""XP: dump VisibilityShapes / MorphShapes vs trmbf morph buffers for rel-03 and stock tr0007 (read-only probe)."""
import sys, json
import W4_ground_blend as G
def show(tag, msh, mbf):
    a, b = G.fb_read(msh, 'trmsh'), G.fb_read(mbf, 'trmbf')
    print(tag, 'bufkeys', list(b['TRMeshBuffers'][0].keys()))
    for m, buf in zip(a['Meshes'], b['TRMeshBuffers']):
        vs, ms = m.get('VisibilityShapes') or [], m.get('MorphShapes') or []
        mt = buf.get('MorphTargets') or []
        print(' ', m['Name'][:22], 'parts', [(p.get('indexOffset'), p['indexCount']) for p in m['meshParts']], 'vis', len(vs), [v['Name'][:18] for v in vs[:2]],
              'morph', len(ms), json.dumps(ms[:1])[:90], 'mbf_morph', len(mt), 'vb', [len(x['Bytes']) for x in buf['VertexBuffer']], 'F12', m.get('Field_12'))
R='D:/Games/Paldea/pc-agent-20261114/private/w24/chars3g-rel-03/tr0040_friend-tr0040_00/romfs/ik_chara/model_uq/tr4003_00_friendxx/tr4003_00.'
show('rel-03', open(R+'trmsh','rb').read(), open(R+'trmbf','rb').read())
from W4_streaming_tree import resolve, ZA
from probe_world_resources import _Budget
ps=['ik_chara/model_uq/tr0007_00_friend_f/tr0007_00.trmsh','ik_chara/model_uq/tr0007_00_friend_f/tr0007_00.trmbf']
g=resolve(ZA, ps, _Budget(), limit=64<<20); show('stock0007', bytes(g[ps[0]]), bytes(g[ps[1]]))
