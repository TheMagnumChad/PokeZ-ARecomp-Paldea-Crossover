"""VY: vy89-sea-resident: the whole sea as ONE resident model, as SV draws it (objects_un_sea01 = one plane over
x -47500..52500 in world_resident). Why (85c2hs2 f02900, user crop): the sea ends at a straight line short of the sea
stacks, sky between. W4V cut Violet's sea into 97 tile models (p1_wrld_water_XXYY, 500 m bounds each, placed in the
always-loaded p1_wrld_wtr subscene) + p1_wrld_ocean (everything outside the 5 km grid, 100 km bounds). All 98 objects
carry the same ModelComponent; the ocean, whose bounds contain the camera, always draws; the tile pieces drop out with
distance (per-object culling on their 500 m bounds: the straight, tile-aligned far edge seen since 86c3). Here:
  - every tile model's SEA meshes (materials objects_un_sea01_*: main surface, shoreline waves, water03) move into
    p1_wrld_ocean as extra meshes, vertices shifted by the tile's placement (same triangles/attributes, nothing else);
  - tile models keep their lake/river/waterfall meshes (objects_un_water01_*); a tile left with none is dropped from
    p1_wrld_wtr (scene round-trips byte-exact through W4_scene_write);
  - the p1_wrld_wtr scenes come from vy28-sea (its sea-floor objects kept), else the store;
  - materials come from vy84-sea-hfog where it has the file (fog-off water01 rows), else the store; rows are unioned by
    name (asserted identical).
Usage: VY_sea_resident.py OUT_DIR
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np

import W4_ground_blend as G
import W4_scene_write as W
import W6C_scene as S6

STORE = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')
VY28 = Path('D:/Games/Paldea/pc-agent-20261114/private/vy28-sea/romfs')
VY84 = Path('D:/Games/Paldea/pc-agent-20261114/private/vy84-sea-hfog/romfs')
FG = 'field_graphic/p1'
SCN = 'world/ik_scene/field/area/p1_wrld/sub_scene/p1_wrld_wtr_/p1_wrld_wtr{}.trscn'
SEA = 'objects_un_sea01_'


def src(rel):
    return (VY84 / rel) if (VY84 / rel).exists() else (STORE / rel)


def is_sea(me):
    names = {p['MaterialName'] for p in me['meshParts']}
    assert all(n.startswith(SEA) for n in names) or not any(n.startswith(SEA) for n in names), names
    return all(n.startswith(SEA) for n in names)


def shift(me, buf, t):
    st = me['vertexDeclaration'][0]['vertexElementSizes'][0]['elementSize']
    v = np.frombuffer(bytes(buf['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, st).copy()
    p = v[:, :12].copy().view('<f4').reshape(-1, 3) + np.asarray(t, np.float32)
    v[:, :12] = p.astype('<f4').view(np.uint8).reshape(-1, 12)
    me = json.loads(json.dumps(me))
    for k in ('MinBound', 'MaxBound'):
        for a, d in zip('XYZ', t):
            me['boundingBox'][k][a] += d
    for a, d in zip('XYZ', t):
        me['clipSphere'][a] += d
    return me, dict(buf, VertexBuffer=[{'Bytes': list(v.tobytes())}])


def main(out):
    out = Path(out); assert not out.exists(), out
    files = {}
    scenes = {s: W.parse(((VY28 if (VY28 / SCN.format(s)).exists() else STORE) / SCN.format(s)).read_bytes()) for s in ('', '_0')}
    oc_d = f'{FG}/p1_wrld_wocean/p1_wrld_ocean'
    om = G.fb_read(src(oc_d + '.trmsh').read_bytes(), 'trmsh'); ob = G.fb_read(src(oc_d + '.trmbf').read_bytes(), 'trmbf')
    ot = G.fb_read(src(oc_d + '.trmtr').read_bytes(), 'trmtr')
    rows = {m['Name']: json.dumps(m, sort_keys=True) for m in ot['Materials']}
    moved, dropped, kept = 0, [], 0
    for o in scenes['_0']['objects']:
        nm = S6.name(o)
        if 'ocean' in nm or not nm.startswith('w4v_w'):
            continue
        t = S6.pose(o)[2]; xy = nm.split('_')[1][1:5]; base = f'{FG}/p1_wrld_wn{xy}/p1_wrld_water_{xy}'
        m = G.fb_read(src(base + '.trmsh').read_bytes(), 'trmsh'); bf = G.fb_read(src(base + '.trmbf').read_bytes(), 'trmbf')
        tr = G.fb_read(src(base + '.trmtr').read_bytes(), 'trmtr')
        keep_m, keep_b = [], []
        for me, buf in zip(m['Meshes'], bf['TRMeshBuffers']):
            if is_sea(me):
                me2, buf2 = shift(me, buf, t)
                me2['Name'] = me2['Name'].replace('p1_wrld_water_', 'p1_wrld_ocean_t')
                me2['Field_12'] = me2['Field_12'].replace('p1_wrld_water_', 'p1_wrld_ocean_t')
                om['Meshes'].append(me2); ob['TRMeshBuffers'].append(buf2); moved += 1
                for p in me['meshParts']:
                    row = next(r for r in tr['Materials'] if r['Name'] == p['MaterialName'])
                    j = json.dumps(row, sort_keys=True)
                    if rows.setdefault(row['Name'], j) == j and row['Name'] not in {r['Name'] for r in ot['Materials']}:
                        ot['Materials'].append(row)
                    assert rows[row['Name']] == j, row['Name']
            else:
                keep_m.append(me); keep_b.append(buf)
        if not keep_m:
            dropped.append(nm); continue
        kept += 1
        if len(keep_m) == len(m['Meshes']):
            continue
        files[base + '.trmsh'] = G.fb_write(dict(m, Meshes=keep_m), 'trmsh')
        files[base + '.trmbf'] = G.fb_write(dict(bf, TRMeshBuffers=keep_b), 'trmbf')
        mdl = G.fb_read(src(base + '.trmdl').read_bytes(), 'trmdl')
        lo = [min(me['boundingBox']['MinBound'][a] for me in keep_m) for a in 'XYZ']
        hi = [max(me['boundingBox']['MaxBound'][a] for me in keep_m) for a in 'XYZ']
        mdl['Bounds'] = {'MinBound': dict(zip('XYZ', lo)), 'MaxBound': dict(zip('XYZ', hi))}
        c = [(x + y) / 2 for x, y in zip(lo, hi)]
        mdl['Field_06'] = {'X': c[0], 'Y': c[1], 'Z': c[2], 'W': float(np.linalg.norm(np.subtract(hi, lo)) / 2)}
        files[base + '.trmdl'] = G.fb_write(mdl, 'trmdl')
    files[oc_d + '.trmsh'] = G.fb_write(om, 'trmsh'); files[oc_d + '.trmbf'] = G.fb_write(ob, 'trmbf')
    files[oc_d + '.trmtr'] = G.fb_write(ot, 'trmtr')
    for s, sc in scenes.items():
        sc['objects'] = [o for o in sc['objects'] if S6.name(o) not in dropped]
        files[SCN.format(s)] = W.write(sc)
    rep = {'sea_meshes_moved_to_ocean': moved, 'tile_objects_dropped': len(dropped), 'tile_objects_kept': kept,
           'ocean_meshes': len(om['Meshes']), 'ocean_materials': len(ot['Materials'])}
    man = {}
    for rel, b in files.items():
        p = out / 'romfs' / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
        man[rel] = {'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}
    (out / f'{out.name}.json').write_text(json.dumps({'src': 'VY_sea_resident.py (sea = one resident ocean model, as SV objects_un_sea01; on vy84)', 'report': rep, 'files': man}, indent=1))
    print(rep)


if __name__ == '__main__':
    main(sys.argv[1])
