"""XP: per-mesh vertex-declaration / vertex-buffer counts, Nemona packs vs stock Z-A NPCs (read-only)."""
import W4_ground_blend as G
from W4_streaming_tree import resolve, ZA
from probe_world_resources import _Budget
def cnt(msh, mbf):
    a, b = G.fb_read(msh, 'trmsh'), G.fb_read(mbf, 'trmbf')
    return [(m['Name'][:16], len(m['vertexDeclaration']), len(x['VertexBuffer'])) for m, x in zip(a['Meshes'], b['TRMeshBuffers'])]
P = 'D:/Games/Paldea/pc-agent-20261114/private/'
for tag, root in (('rel-03', P + 'w24/chars3g-rel-03/'), ('pg-02', P + 'w24/chars3g-pg-02/')):
    for lod in ('', '_lod1', '_lod2'):
        r = root + 'tr0040_friend-tr0040_00/romfs/ik_chara/model_uq/tr4003_00_friendxx/tr4003_00' + lod + '.'
        c = cnt(open(r + 'trmsh', 'rb').read(), open(r + 'trmbf', 'rb').read())
        print(tag, lod or 'lod0', 'multi', [x for x in c if x[1] > 1 or x[2] > 1])
tot = mx = 0
for f in ('tr0007_00_friend_f', 'tr4000_00_primitiv', 'tr4003_00_friendxx', 'tr4006_00_juniorxx', 'tr4008_00_seniorxx', 'tr4009_00_principa', 'tr4035_00_eviilxxx', 'tr4085_00_artistxx'):
    st = f[:9]; ps = [f'ik_chara/model_uq/{f}/{st}.trmsh', f'ik_chara/model_uq/{f}/{st}.trmbf']
    g = resolve(ZA, ps, _Budget(), limit=64 << 20)
    if any(g.get(p) is None for p in ps): print('stock', f, 'not found'); continue
    c = cnt(bytes(g[ps[0]]), bytes(g[ps[1]])); tot += len(c); mx = max([mx] + [max(x[1], x[2]) for x in c])
    print('stock', f, len(c), 'meshes, max decl/vb', max(max(x[1], x[2]) for x in c))
print('stock total meshes', tot, 'max streams', mx)
