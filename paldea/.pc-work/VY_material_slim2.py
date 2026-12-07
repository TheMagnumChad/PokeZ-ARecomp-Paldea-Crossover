"""VY: per-draw host cost, revised on XP_draw_cost.md (host keeps per PROGRAM only its last texture set and last pipeline;
looks up every bound slot per draw; a placeholder slot costs as much as a real one). Unmounted layers.

  vy53-placeholder (rebuilt) DROP where the shader option allows, else SHARE:
      neutral uniform placeholder + its Enable<Slot> option present -> option 'False' (slot no longer bound):
        MetallicMap/1 black, EmissionColorMap black, AOMap/1 white, NormalMap/1 flat (128,128),
        RoughnessMap/1 uniform v -> off + float Roughness / RoughnessLayer1 = v/255 (only if that float exists)
      other placeholders (LayerMaskMap, DetailMaskMap, ... no option) -> one canonical file per identical content.
      Built on the effective bytes (vy50 > vy42 > store); supersedes vy50 for files it touches.
  vy54-ground-tile    The whole tile's ground in the tile's FIRST sub-mesh model, one mesh per layer pair (split only at
      65,535 vertices: 16-bit indices as stock), meshes ordered by pair, sharing vy52's tile material file; the other 15
      sub-mesh models become empty (0 meshes). No scene edit (the 16 carriers stay; 15 point at empty models).
      Draws per tile = pairs (+splits) instead of merged parts; consecutive draws never repeat a texture set.
      RISK: an empty model may not be accepted by the engine (not tested); fallback = vy52 alone.
Usage: VY_material_slim2.py counts | build OUT_PARENT
"""
import json, posixpath, sys
from collections import defaultdict, Counter
from pathlib import Path

import numpy as np

import W4_ground_blend as G
from VY_budget_layers import write
from VY_material_slim import ROOTS, effective, P, ground_shared

VY49 = P / 'vy49-ground-parts/romfs'
COURT = ['ground_un_area01_cave01', 'ground_un_region00_cliff51', 'ground_un_region00_cliff40', 'ground_un_region00_cliff22',
         'ground_un_region00_cliff44', 'ground_un_region00_com_cliff05', 'ground_un_region00_com_cliff02',
         'ground_un_rock01_red', 'ground_un_rock02_red', 'ground_un_rock03_red', 'ground_un_rock04_red', 'ground_un_rock05_red']
NEUTRAL = {'MetallicMap': 'black', 'MetallicMap1': 'black', 'EmissionColorMap': 'black', 'AOMap': 'white', 'AOMap1': 'white',
           'NormalMap': 'flat', 'NormalMap1': 'flat', 'RoughnessMap': 'any', 'RoughnessMap1': 'any'}
RFLOAT = {'RoughnessMap': 'Roughness', 'RoughnessMap1': 'RoughnessLayer1'}


def placeholders(scope=None):
    import W10C_tex as T
    import W12_env
    W12_env.toolkit()
    import za_formats as zf
    mtrs = set()
    for r in ROOTS:
        mtrs |= {p.relative_to(r).as_posix() for p in (r / 'field_graphic/terrain_model').glob('*/*.trmtr')}
    if scope:
        mtrs = {m for m in mtrs if m.split('/')[2] in scope}
    pix = {}
    def uniform(rel):
        if rel not in pix:
            p = effective(rel); v = None
            if p is not None:
                b = p.read_bytes(); t = zf.Bntx(b).textures[0]
                if t.width <= 32 and t.height <= 32:
                    a = np.asarray(T.decode(b)[0]).reshape(-1, 4).astype(float)
                    if (t.width <= 4 and t.height <= 4) or a.std(0).max() < 1.0:
                        v = (tuple(np.round(a.mean(0)).astype(int)), (t.ftype, t.variant, t.width, t.height))
            pix[rel] = v
        return pix[rel]
    def neutral(kind, rgba):
        r, g, b, _ = rgba
        return {'black': max(r, g, b) <= 2, 'white': r >= 253, 'flat': abs(r - 128) <= 2 and abs(g - 128) <= 2, 'any': True}[kind]
    canon, out = {}, {}
    st = Counter()
    var_before, var_after = set(), set()
    for rel in sorted(mtrs):
        t = G.fb_read(effective(rel).read_bytes(), 'trmtr')
        base = posixpath.dirname(rel); changed = False
        for m in t['Materials']:
            if not m['Shader']:
                continue
            vals = {v['Name']: v for v in m['Shader'][0]['Values']}
            var_before.add((m['Shader'][0]['Name'], json.dumps(sorted((k, v['Value']) for k, v in vals.items()))))
            floats = {p['Name']: p for p in m['FloatParams']}
            for x in m['Textures']:
                trel = posixpath.normpath(posixpath.join(base, x['File']))
                st['bindings'] += 1
                u = uniform(trel)
                if u is None:
                    continue
                st['placeholders'] += 1
                opt = vals.get('Enable' + x['Name'])
                kind = NEUTRAL.get(x['Name'])
                if opt is not None and opt['Value'] == 'True' and kind and neutral(kind, u[0]):
                    fl = RFLOAT.get(x['Name'])
                    if kind == 'any' and (fl not in floats):
                        pass
                    else:
                        if kind == 'any':
                            floats[fl]['Value'] = round(u[0][0] / 255.0, 4)
                        opt['Value'] = 'False'; st['dropped'] += 1; changed = True
                        continue
                c = canon.setdefault((u[1], u[0]), trel)
                if c != trel:
                    x['File'] = posixpath.relpath(c, base); st['shared'] += 1; changed = True
            var_after.add((m['Shader'][0]['Name'], json.dumps(sorted((k, v['Value']) for k, v in vals.items()))))
        if changed:
            out[rel] = G.fb_write(t, 'trmtr')
    st.update(material_files=len(mtrs), files_changed=len(out), variants_before=len(var_before), variants_after=len(var_after))
    return out, dict(st)


def tile_mesh(tile):
    """{rel: bytes} for one tile + (draws before = merged parts, after = meshes, set changes before/after)."""
    import VY_ground_regions as R
    from W4_area_import import read_tile, tile_origin, HEIGHT_SCALE, TILE_TEXELS, TILE_WORLD
    from W4_area_visible import folder
    info, words = read_tile(tile)
    size = info['width']
    h = np.frombuffer(words, '<u2').reshape(size, size).astype(np.float64) * float(HEIGHT_SCALE)
    x0, z0 = (float(v) for v in tile_origin(tile, info['row_bounds_x'], info.get('bounds_z')))
    texel = TILE_WORLD / TILE_TEXELS
    dirs = [folder(tile, k).name for k in range(16)]
    anchors = []
    for k in range(16):
        c0, r0 = (k % 4) * 128, (k // 4) * 128
        anchors.append(np.array([x0 + c0 * texel, h[r0, c0], z0 + r0 * texel]))
    decl, pieces, seq_before = None, defaultdict(list), []
    for k, d in enumerate(dirs):
        base = VY49 / 'field_graphic/p1' / d
        msh = G.fb_read((base / 'a_sch_studio01.trmsh').read_bytes(), 'trmsh')['Meshes'][0]
        buf = G.fb_read((base / 'a_sch_studio01.trmbf').read_bytes(), 'trmbf')['TRMeshBuffers'][0]
        decl = decl or msh['vertexDeclaration']
        v = np.frombuffer(bytes(buf['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, G.STRIDE).copy()
        pos = v[:, :12].view('<f4').reshape(-1, 3).astype(np.float64) + (anchors[k] - anchors[0])
        v[:, :12] = pos.astype('<f4').view(np.uint8).reshape(-1, 12)
        idx = np.frombuffer(bytes(buf['IndexBuffer'][0]['Bytes']), '<u2').astype(np.int64)
        off = 0
        for p in msh['meshParts']:
            n = p['indexCount']; at = p.get('indexOffset', off); off = at + n
            pieces[p['MaterialName']].append((v, idx[at:at + n]))
            seq_before.append(p['MaterialName'])
    meshes, bufs = [], []
    for mat in sorted(pieces):
        cur_v, cur_i, nv = [], [], 0
        def flush():
            if not cur_i:
                return
            V = np.concatenate(cur_v); I = np.concatenate(cur_i).astype('<u2')
            pts = V[:, :12].copy().view('<f4').reshape(-1, 3)
            lo, hi = pts.min(0).astype(float), pts.max(0).astype(float); c = (lo + hi) / 2
            v3 = lambda q: {'X': float(q[0]), 'Y': float(q[1]), 'Z': float(q[2])}
            meshes.append({'Name': f'um_ground_{mat}_{len(meshes)}_shape', 'boundingBox': {'MinBound': v3(lo), 'MaxBound': v3(hi)},
                           'IndexType': 'SHORT', 'vertexDeclaration': decl,
                           'meshParts': [{'indexCount': int(len(I)), 'MaterialName': mat, 'vertexDeclarationIndex': 0}],
                           'clipSphere': {**v3(c), 'Radius': float(np.linalg.norm(pts - c, axis=1).max())},
                           'boneWeight': [], 'VisibilityShapes': [], 'Field_12': '', 'MorphShapes': []})
            bufs.append({'IndexBuffer': [{'Bytes': list(I.tobytes())}], 'VertexBuffer': [{'Bytes': list(V.tobytes())}], 'MorphTargets': []})
        for v, i in pieces[mat]:
            used, inv = np.unique(i, return_inverse=True)
            if nv + len(used) > 65535:
                flush(); cur_v, cur_i, nv = [], [], 0
            cur_v.append(v[used]); cur_i.append(inv + nv); nv += len(used)
        flush()
    allp = np.concatenate([np.frombuffer(bytes(b['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, G.STRIDE)[:, :12].copy().view('<f4').reshape(-1, 3) for b in bufs])
    lo, hi = allp.min(0).astype(float), allp.max(0).astype(float); c = (lo + hi) / 2
    v3 = lambda q: {'X': float(q[0]), 'Y': float(q[1]), 'Z': float(q[2])}
    out = {}
    home = f'field_graphic/p1/{dirs[0]}/'
    out[home + 'a_sch_studio01.trmsh'] = G.fb_write({'Meshes': meshes, 'bufferFilePath': 'a_sch_studio01.trmbf'}, 'trmsh')
    out[home + 'a_sch_studio01.trmbf'] = G.fb_write({'TRMeshBuffers': bufs}, 'trmbf')
    out[home + 'a_sch_studio01.trmdl'] = G.fb_write({'Meshes': [{'PathName': 'a_sch_studio01.trmsh'}], 'Materials': ['a_sch_studio01.trmtr'],
                                                     'LODs': [], 'Bounds': {'MinBound': v3(lo), 'MaxBound': v3(hi)},
                                                     'Field_06': {**v3(c), 'W': float(np.linalg.norm(allp - c, axis=1).max())}}, 'trmdl')
    for d in dirs[1:]:
        b = f'field_graphic/p1/{d}/'
        out[b + 'a_sch_studio01.trmsh'] = G.fb_write({'Meshes': [], 'bufferFilePath': 'a_sch_studio01.trmbf'}, 'trmsh')
        out[b + 'a_sch_studio01.trmbf'] = G.fb_write({'TRMeshBuffers': []}, 'trmbf')
    changes_before = sum(1 for i, m in enumerate(seq_before) if i == 0 or m != seq_before[i - 1])
    return out, {'draws_before': len(seq_before), 'draws_after': len(meshes), 'pairs': len(pieces),
                 'set_changes_before': changes_before, 'set_changes_after': len({mm['meshParts'][0]['MaterialName'] for mm in meshes})}


if __name__ == '__main__':
    _, court = placeholders(set(COURT))
    print('placeholders court cliffs/cave/rocks', court)
    ph, allrep = placeholders()
    print('placeholders all terrain_model', allrep)
    gs, _ = ground_shared()
    tm, rep = {}, {}
    from W4_area_visible import folder
    tiles = sorted({f'{int(p.name[1:], 16) // 16 // 10:02}_{int(p.name[1:], 16) // 16 % 10:02}' for p in (VY49 / 'field_graphic/p1').glob('m*')})
    for t in tiles:
        f, r = tile_mesh(t); tm.update(f); rep[t] = r
    for t in ('04_01', '05_01', '04_02', '05_02'):
        print('ground', t, rep[t])
    tot = {k: sum(r[k] for r in rep.values()) for k in ('draws_before', 'draws_after', 'set_changes_before', 'set_changes_after')}
    print('ground all tiles', tot)
    if sys.argv[1:2] != ['build']:
        sys.exit()
    out = Path(sys.argv[2])
    import shutil
    if (out / 'vy53-placeholder').exists():
        shutil.rmtree(out / 'vy53-placeholder')                 # mine, unmounted (share-only version, superseded)
    r = write(out / 'vy53-placeholder', ph); print('vy53', len(r))
    tm.update({k: v for k, v in gs.items() if k not in tm and k.endswith('.trmtr')})   # tile material file (vy52 superset)
    r = write(out / 'vy54-ground-tile', tm); print('vy54', len(r), 'files', sum(x['bytes'] for x in r.values()) // 2 ** 20, 'MB')
