"""VY: DLC water, the Paldea ocean rule in both variants (vy41-dlc-water-g0 / vy41-dlc-water-floor). Unmounted.

The DLC water IS staged (W4D far parts p1_pkfr / p1_pbfr, always loaded): Kitakami objects_un_dlc1_water01 (rivers,
deep river, 13 waterfalls), area05/06/07 lakes + cave water, sl_coldwater01; Blueberry objects_un_dlc2_sea01_e/_n,
water01_e/_s/_w, water_outside01, cave water. Same Water shader rows as Paldea. Vertex colours: Kitakami's river/lake
surfaces carry G ~ 0 (the Paldea near-shore pattern: should tint); Blueberry's open-sea surfaces are white
(255,255,255, the Paldea ocean pattern that draws untinted).
OCEAN = 'g0'    : G -> 0 on every open-sea mesh (Water material, mean vertex G > 128, not a waterfall), both regions.
OCEAN = 'floor' : a floor 1 m under each open-sea mesh, its own triangles (VY_sea_floor's two solid sea layers, unique
                  internal names), placed by a clone of the sea's own scene object in the far scene (same-length path).
Kitakami has no open sea: its floor variant is empty; its g0 variant touches only white-pattern meshes (if any).
Usage: VY_dlc_water.py g0|floor OUT_DIR | --check
"""
import hashlib, json, re, sys
from pathlib import Path

import numpy as np

import W4_ground_blend as G
import W4_scene_write as W

STAGE = Path('D:/Games/Paldea/pc-agent-20261114/private/claude2/w4-staging')
ROMFS = 'overlay/mods/violet-station-assets/romfs'
TM = 'field_graphic/terrain_model'
FAR = {'p1_dlc1': 'p1_pkfr', 'p1_dlc2': 'p1_pbfr'}
SCENE = 'world/ik_scene/field/unity_output/{s}_/{s}{x}.trscn'


def water_meshes(area):
    """[(model rel path, mesh index, material, mean G, stride, colour offset)] for Water-shader meshes."""
    root = STAGE / area / ROMFS / TM
    out = []
    for mtr in root.rglob('*.trmtr'):
        t = G.fb_read(mtr.read_bytes(), 'trmtr')
        water = {m['Name'] for m in t['Materials'] if m['Shader'] and m['Shader'][0]['Name'] == 'Water'}
        if not water:
            continue
        for msh in mtr.parent.glob('*.trmsh'):
            if msh.stem.endswith(('_lod1', '_lod2')):
                continue
            m = G.fb_read(msh.read_bytes(), 'trmsh')
            bf = G.fb_read(msh.with_suffix('.trmbf').read_bytes(), 'trmbf')
            for i, (me, buf) in enumerate(zip(m['Meshes'], bf['TRMeshBuffers'])):
                mats = [p['MaterialName'] for p in me['meshParts']]
                if len(mats) != 1 or mats[0] not in water or 'waterfall' in mats[0]:
                    continue
                els = me['vertexDeclaration'][0]['vertexElements']
                col = [e for e in els if e['vertexUsage'] == 'COLOR' and e['vertexFormat'].startswith('R8_G8_B8_A8')]
                if not col:
                    continue
                off = col[0].get('vertexElementOffset', 0)
                vb = bytes(buf['VertexBuffer'][0]['Bytes'])
                stride = off + 4 if (len(vb) % (off + 4) == 0) else None
                if stride is None:
                    continue
                g = np.frombuffer(vb, np.uint8).reshape(-1, stride)[:, off + 1].mean()
                out.append((msh.relative_to(root.parent.parent).as_posix(), i, mats[0], float(g), stride, off))
    return out


def g0(area, sel):
    out = {}
    for rel, idx in sorted({(r, i) for r, i, *_ in sel}):
        path = STAGE / area / ROMFS / rel
        rel_bf = rel.replace('.trmsh', '.trmbf')
        body = out.get(rel_bf) or (STAGE / area / ROMFS / rel_bf).read_bytes()
        bf = G.fb_read(body, 'trmbf')
        _, _, _, _, stride, off = next(x for x in sel if x[0] == rel and x[1] == idx)
        a = np.frombuffer(bytes(bf['TRMeshBuffers'][idx]['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, stride).copy()
        a[:, off + 1] = 0
        bf['TRMeshBuffers'][idx]['VertexBuffer'][0]['Bytes'] = list(a.tobytes())
        out[rel_bf] = G.fb_write(bf, 'trmbf')
    return out


def floor(area, sel):
    """One floor model per sea .trmdl (its open-sea meshes' triangles, 1 m lower) + far-scene clones + textures."""
    import VY_sea_floor as S
    out, done = {}, 0
    far = W.parse((STAGE / area / ROMFS / SCENE.format(s=FAR[area], x='_0')).read_bytes())
    for mdl in sorted({r.replace('.trmsh', '.trmdl') for r, *_ in sel}):
        pts, idx = [], []
        msh_rel = mdl.replace('.trmdl', '.trmsh')
        m = G.fb_read((STAGE / area / ROMFS / msh_rel).read_bytes(), 'trmsh')
        bf = G.fb_read((STAGE / area / ROMFS / msh_rel.replace('.trmsh', '.trmbf')).read_bytes(), 'trmbf')
        for r, i, _, _, stride, _ in sel:
            if r != msh_rel:
                continue
            vb = np.frombuffer(bytes(bf['TRMeshBuffers'][i]['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, stride)
            p = vb[:, :12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
            ib = np.frombuffer(bytes(bf['TRMeshBuffers'][i]['IndexBuffer'][0]['Bytes']), '<u2').astype(np.int64)
            idx.append(ib + sum(len(x) for x in pts)); pts.append(p)
        p = np.concatenate(pts); ib = np.concatenate(idx)
        p[:, 1] = p[:, 1].min() - 1.0
        new = mdl.replace('/objects_un_', '/objects_vf_')                  # same length, own folder
        assert len(new) == len(mdl)
        d = new.rsplit('/', 1)[0] + '/'
        rec = np.zeros(len(p), dtype=[('p', '<f4', 3), ('n', '<f2', 4), ('t', '<f2', 4), ('uv', '<f4', 2), ('c', '<f4', 4)])
        rec['p'] = p; rec['n'][:, :3] = (0, 1, 0); rec['t'] = (1, 0, 0, -1); rec['uv'] = p[:, [0, 2]] / G.BASE_SCALE
        rec['c'][:, 0] = 0.6; rec['c'][:, 3] = 1
        files = G.model_files(rec['p'], [(59, 59, len(ib))], ib.astype('<u2').tobytes(), rec.tobytes())
        mt = G.fb_read(files[G.MODEL + '.trmtr'], 'trmtr'); row = mt['Materials'][0]; row['Name'] = 'p1_tl_sea_s00_d00'
        names = {'BaseColorMap': 's00_alb', 'NormalMap': 's00_nrm', 'PackedMap': 's00_orh', 'BaseColorMap1': 'd00_alb',
                 'NormalMap1': 'd00_nrm', 'PackedMap1': 'd00_orh'}
        for tex in row['Textures']:
            tex['File'] = f'p1_tl_sea_{names[tex["Name"]]}.bntx'
        for prm in row['FloatParams']:
            if prm['Name'] in ('Tiling', 'Tiling1'): prm['Value'] = 1.0
        files[G.MODEL + '.trmtr'] = G.fb_write(mt, 'trmtr')
        ms = G.fb_read(files[G.MODEL + '.trmsh'], 'trmsh'); ms['Meshes'][0]['meshParts'][0]['MaterialName'] = row['Name']
        files[G.MODEL + '.trmsh'] = G.fb_write(ms, 'trmsh')
        stem = new.rsplit('/', 1)[1][:-6]
        for k, v in files.items():                                       # a_sch_studio01.* -> <stem>.* (same path)
            out[d + stem + k[len(G.MODEL):]] = v
        for k, v in S.textures().items():
            out[d + k.rsplit('/', 1)[1]] = v
        objs = [o for o in far['objects'] if any(mdl.encode() in c['payload'] for c in o['children'])]
        for o in objs:
            far['objects'].append(dict(o, children=[dict(c, payload=c['payload'].replace(mdl.encode(), new.encode())) for c in o['children']]))
        done += len(objs)
    if done:
        body = W.write(far)
        assert W.parse(body) == far
        for x in ('', '_0'):
            out[SCENE.format(s=FAR[area], x=x)] = body
    return out, done


def build(mode):
    out, rep = {}, {}
    for area in FAR:
        meshes = water_meshes(area)
        sel = [m for m in meshes if m[3] > 128]
        rep[area] = {'water_meshes': len(meshes), 'open_sea_meshes': [(m[0].split('/')[-1], m[2][-24:], round(m[3])) for m in sel]}
        if mode == 'g0':
            out.update(g0(area, sel))
        elif sel:
            sel = [m for m in sel if 'cave' not in m[0]]                 # cave water has its own cave floor
            fs, n = floor(area, sel); out.update(fs); rep[area]['scene_clones'] = n
    return out, rep


if __name__ == '__main__':
    if sys.argv[1:] in ([], ['--check']):
        for mode in ('g0', 'floor'):
            f, rep = build(mode); print(mode, len(f), 'files', json.dumps(rep)[:600])
        sys.exit()
    mode, root = sys.argv[1], Path(sys.argv[2]); assert mode in ('g0', 'floor') and not root.exists()
    f, rep = build(mode); rows = {}
    for rel, body in f.items():
        d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
        rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    (root / f'{root.name}.json').write_text(json.dumps({'src': 'VY_dlc_water.py', 'ocean': mode, 'report': rep, 'files': rows}, indent=1))
    print(root, len(rows), 'files')
