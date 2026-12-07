"""XP: stock Z-A uq NPC census: meshes with >1 vertex declaration / vertex buffer, VisibilityShapes, max bone table (read-only)."""
import W24_extract as X, W4_ground_blend as G
inv = X.inventory()['za']
folders = sorted(k for k in inv.get('uq', {}))[:40] if isinstance(inv.get('uq'), dict) else sorted(inv.get('uq', []))[:40]
paths = {}
for f in folders:
    st = f.split('/')[-1][:9]
    paths[f] = [f'ik_chara/model_uq/{f.split("/")[-1]}/{st}.trmsh', f'ik_chara/model_uq/{f.split("/")[-1]}/{st}.trmbf']
got = {}
for v in list(paths.values())[:20]:
    try: got.update(X.za_read(v))
    except Exception as e: print('skip', v[0][-30:], str(e)[:40])
n = multi = vis = mx = models = 0
for f, (a, b) in paths.items():
    if not got.get(a) or not got.get(b): continue
    models += 1
    m, bb = G.fb_read(got[a], 'trmsh'), G.fb_read(got[b], 'trmbf')
    for x, y in zip(m['Meshes'], bb['TRMeshBuffers']):
        n += 1; multi += len(x['vertexDeclaration']) > 1 or len(y['VertexBuffer']) > 1
        vis += bool(x.get('VisibilityShapes')); mx = max(mx, len(x.get('boneWeight', [])))
print('stock models', models, 'of', len(folders), 'meshes', n, 'multi-stream', multi, 'with VisibilityShapes', vis, 'max bone table', mx)
