"""VY: open-sea colour (vy28-sea). Replaces vy24-seabed (do not mount both).

vhn-82f (no floor): past the tile water (z > -500, north of the court) the sea shows the sky colour. vhn-82t (vy24 floor at
y -2): the same area shows the floor as a flat grey slab (sampled 148,164,163, the same tone as the fogged stacks) and a
pale strip above it where the floor is cut by the far plane. Either way the sea there gets NO depth tint, although
p1_wrld_ocean (a 100 km Water plane at y 27, holed over the tile grid) is read and uses the same material row as the
near tile water (objects_un_sea01_water01: depth fade 1.5, WaterFogColorNear 0.5/1.5/0.25, WaterFogColorFar 0.3 grey,
WaterFogFarLength 80). Why the ocean plane draws untinted is not known (shader-side; inference: its depth fade needs
something behind it within range). So the fix does not rely on it:
  a floor 1 m under the surface (y 26) with exactly the ocean plane's own triangles (so it covers only the open sea:
  no terrain exists there, nothing in the grid is covered), Z-A's ground material with two solid "sea" layers:
  shallow teal at the grid edge -> deep blue from 1.5 km out (vertex R by distance from the grid). Seen through the
  water if the plane draws, directly if it does not; 1 m deep means its far-plane cut sits at the horizon (no strip).
Textures get unique internal BNTX names (p1_tl_sea_s00_* / p1_tl_sea_d00_*; Z-A resolves textures by internal name).
Usage: VY_sea_floor.py OUT_DIR | --check
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np

import W4_ground_blend as G
import W4_scene_write as W
import VY_seabed as S
from VY_surface_first import SRC
from VY_tex_names import rename

FLOOR_Y = 26.0
FADE = 1500.0                                   # metres from the grid edge to full deep colour
GRID = (0.0, 5000.0, -5500.0, -500.0)           # x0, x1, z0, z1 of the terrain tiles (W4_area_import.tile_origin)
DIR = 'field_graphic/p1/p1_wrld_sflr0/'
NEW = (DIR + G.MODEL + '.trmdl').encode()
assert len(NEW) == len(S.OCEAN)
SHALLOW, DEEP = (30, 118, 128), (14, 52, 88)    # sRGB albedo; shallow ~ the rendered near-shore band (17,109,120)
LAYERS = {'s00': SHALLOW, 'd00': DEEP}


def ocean_tris():
    d = Path(SRC) / 'field_graphic/p1/p1_wrld_wocean'
    b = G.fb_read((d / 'p1_wrld_ocean.trmbf').read_bytes(), 'trmbf')['TRMeshBuffers'][0]
    vb = bytes(b['VertexBuffer'][0]['Bytes'])
    a = np.frombuffer(vb, dtype=[('p', '<f4', 3), ('n', '<f2', 4), ('t', '<f2', 4), ('uv', '<f4', 2), ('c', 'u1', 4)])
    ib = np.frombuffer(bytes(b['IndexBuffer'][0]['Bytes']), '<u2')
    m = G.fb_read((d / 'p1_wrld_ocean.trmsh').read_bytes(), 'trmsh')['Meshes'][0]
    n = m['meshParts'][0]['indexCount']
    return a['p'].astype(np.float64), ib[:n]


def textures():
    import W10C_tex as T
    src = G.za_sources()
    out = {}
    for key, rgb in LAYERS.items():
        alb = np.zeros((512, 512, 4), np.uint8); alb[..., :3] = rgb; alb[..., 3] = 255
        nrm = np.zeros((512, 512, 4), np.uint8); nrm[..., 0] = nrm[..., 1] = 128; nrm[..., 3] = 255
        orh = np.zeros((256, 256, 4), np.uint8); orh[..., 0] = 255; orh[..., 1] = 64; orh[..., 2] = 128; orh[..., 3] = 255
        for e, arr in (('alb', alb), ('nrm', nrm), ('orh', orh)):
            body = T.encode_into(arr, src[e])
            out[f'{DIR}p1_tl_sea_{key}_{e}.bntx'] = rename(body, f't1_g_ground01_{e}', f'p1_tl_sea_{key}_{e}')
    return out


def model():
    p, idx = ocean_tris()
    p[:, 1] = FLOOR_Y
    x, z = p[:, 0], p[:, 2]
    dx = np.maximum(np.maximum(GRID[0] - x, x - GRID[1]), 0)
    dz = np.maximum(np.maximum(GRID[2] - z, z - GRID[3]), 0)
    r = np.clip(np.hypot(dx, dz) / FADE, 0, 1)
    rec = np.zeros(len(p), dtype=[('p', '<f4', 3), ('n', '<f2', 4), ('t', '<f2', 4), ('uv', '<f4', 2), ('c', '<f4', 4)])
    rec['p'] = p; rec['n'][:, :3] = (0, 1, 0); rec['t'] = (1, 0, 0, -1)
    rec['uv'] = p[:, [0, 2]] / G.BASE_SCALE
    rec['c'][:, 0] = r; rec['c'][:, 3] = 1
    files = G.model_files(rec['p'], [(59, 59, len(idx))], idx.astype('<u2').tobytes(), rec.tobytes())
    mtr = G.fb_read(files[G.MODEL + '.trmtr'], 'trmtr')
    row = mtr['Materials'][0]
    row['Name'] = 'p1_tl_sea_s00_d00'
    names = {'BaseColorMap': 's00_alb', 'NormalMap': 's00_nrm', 'PackedMap': 's00_orh',
             'BaseColorMap1': 'd00_alb', 'NormalMap1': 'd00_nrm', 'PackedMap1': 'd00_orh'}
    for tex in row['Textures']:
        tex['File'] = f'p1_tl_sea_{names[tex["Name"]]}.bntx'
    for prm in row['FloatParams']:
        if prm['Name'] in ('Tiling', 'Tiling1'):
            prm['Value'] = 1.0
    files[G.MODEL + '.trmtr'] = G.fb_write(mtr, 'trmtr')
    msh = G.fb_read(files[G.MODEL + '.trmsh'], 'trmsh')
    msh['Meshes'][0]['meshParts'][0]['MaterialName'] = row['Name']
    files[G.MODEL + '.trmsh'] = G.fb_write(msh, 'trmsh')
    return files, float(r.min()), float(r.max())


def scene():
    """p1_wrld_wtr with the ocean object cloned onto the new floor model (as VY_seabed, other directory)."""
    raw = (Path(SRC) / S.SCENE.format(s='_0')).read_bytes()
    s = W.parse(raw)
    ocean, = [o for o in s['objects'] if any(S.OCEAN in c['payload'] for c in o['children'])]
    kids = [dict(c, payload=c['payload'].replace(S.OCEAN, NEW)) for c in ocean['children']]
    assert sum(NEW in c['payload'] for c in kids) == 1
    s['objects'].append(dict(ocean, children=kids))
    out = W.write(s)
    assert W.parse(out) == s and len(s['objects']) == 99
    return out


def files():
    m, lo, hi = model()
    out = {DIR + k: v for k, v in m.items()}
    out.update(textures())
    body = scene()
    out.update({S.SCENE.format(s=x): body for x in ('', '_0')})
    return out, {'r_min': round(lo, 3), 'r_max': round(hi, 3)}


if __name__ == '__main__':
    f, rep = files()
    print(rep, len(f), 'files')
    if sys.argv[1:] in ([], ['--check']):
        print('VY28 self-check passed'); sys.exit()
    root = Path(sys.argv[1]); assert not root.exists(); rows = {}
    for rel, body in f.items():
        d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
        rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    (root / 'vy28-sea.json').write_text(json.dumps({'src': 'VY_sea_floor.py', 'report': rep, 'files': rows}, indent=1))
    print(root / 'vy28-sea.json')
