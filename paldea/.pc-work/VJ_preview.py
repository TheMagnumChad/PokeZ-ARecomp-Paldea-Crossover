"""VJ: offline previews of 881 Rushing Currents (old vs new UV/textures) beside Z-A Blastoise rendered the
same way. Static; writes PNGs to D:/Games/Paldea/temp/vj/.

python -I VJ_preview.py [set ...]    sets: old transfer new ref   (default: old new ref)
Output: preview_<set>_<view>.png and compare_<view>.png (old | new | ref side by side).
"""
import sys
from pathlib import Path

TK = r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit'
sys.path.insert(0, TK + r'\source')
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import za_formats as zf
import za_trinity as zt
import VJ_render as R

OUT = Path(r'D:\Games\Paldea\temp\vj')
SRC = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\mods\w12-sv-pokemon\romfs\ik_pokemon\data\pm0881\pm0881_00_00')
NEWTEX = OUT / 'tex'
REF = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\za-root\ik_pokemon\data\pm0009\pm0009_00_00\pm0009_00_00.trmdl')
REF2 = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\sv-root\pokemon\data\pm0324\pm0324_00_00\pm0324_00_00.trmdl')
# name: (yaw, pitch, zoom, target as fraction of bbox or None)
VIEWS = {
    'front': (0, 12, 1.45, None),
    'side': (90, 8, 1.4, None),
    'back': (180, 22, 1.4, None),
    'threequarter': (40, 22, 1.35, None),
    'shell_close': (135, 50, 2.0, (0.5, 0.85, 0.45)),
    'cannon_close': (-35, 20, 2.2, (0.5, 0.7, 0.85)),
}


def bntx(path):
    img = zf.Bntx(Path(path).read_bytes()).textures[0].decode(0, 0, apply_comp_sel=False)
    img = img if hasattr(img, 'convert') else Image.fromarray(img)
    return np.asarray(img.convert('RGBA'), np.float32) / 255.0


def mesh881_old():
    m = zt.read_meshes(str(SRC / 'pm0881_00_00.trmsh'))[0]
    return [{'P': m.attrs['POSITION'], 'N': m.attrs['NORMAL'], 'UV': m.attrs['TEXCOORD_0'],
             'tri': m.indices.reshape(-1, 3), 'tex': bntx(SRC / 'pm0881_00_00_body_a_alb.bntx')}]


def mesh881_new(tex_png, ao_png=None, nrm_png=None, T=None):
    d = np.load(OUT / 'vj-mesh.npz')
    m = zt.read_meshes(str(SRC / 'pm0881_00_00.trmsh'))[0]
    out = {'P': d['P'], 'N': m.attrs['NORMAL'][d['src']], 'UV': d['uv'], 'tri': d['tri'],
           'tex': np.asarray(Image.open(tex_png).convert('RGBA'), np.float32) / 255.0}
    if ao_png and Path(ao_png).is_file():
        out['ao'] = np.asarray(Image.open(ao_png).convert('L'), np.float32) / 255.0
    if nrm_png and Path(nrm_png).is_file() and T is not None:
        out['nrm'] = np.asarray(Image.open(nrm_png).convert('RGB'), np.float32)[..., :2] / 255.0
        out['T'] = T
    return [out]


STAGE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12\mods\w18-vj-881-01\romfs\ik_pokemon\data\pm0881\pm0881_00_00')


def mesh881_stage(rare=False):
    """The packaged revision exactly as the game gets it: stage trmsh/trmbf + stage BNTX textures."""
    ms = zt.read_meshes(str(STAGE / 'pm0881_00_00.trmsh'))
    out = []
    for m in ms:
        water = m.material == 'water_tank'
        pre = 'water_tank' if water else 'body_a'
        alb = STAGE / ('pm0881_00_00_%s_%salb.bntx' % (pre, 'rare_' if rare else ''))
        d = {'P': m.attrs['POSITION'], 'N': m.attrs['NORMAL'], 'UV': m.attrs['TEXCOORD_0'],
             'tri': m.indices.reshape(-1, 3), 'tex': bntx(alb if alb.is_file() else STAGE / 'pm0881_00_00_body_a_alb.bntx')}
        d['ao'] = bntx(STAGE / 'pm0881_00_00_body_a_ao.bntx')[..., 0]
        d['nrm'] = bntx(STAGE / 'pm0881_00_00_body_a_nrm.bntx')[..., :2]
        d['T'] = m.attrs['TANGENT']
        out.append(d)
    return out


STAGE2 = Path(str(STAGE).replace('w18-vj-881-01', 'w18-vj-881-02'))


def mesh881_water(offset=(0.0, 0.0), rare=False):
    """Stage -02: body part as -01, water_tank part with its own albedo, tiled ripple normal (x8) at the given
    UVScaleOffsetNormal offset (what the .tracm curve animates) and a glossy highlight."""
    ms = zt.read_meshes(str(STAGE2 / 'pm0881_00_00.trmsh'))
    ao = bntx(STAGE2 / 'pm0881_00_00_body_a_ao.bntx')[..., 0]
    out = []
    for m in ms:
        water = m.material == 'water_tank'
        base = {'P': m.attrs['POSITION'], 'N': m.attrs['NORMAL'], 'UV': m.attrs['TEXCOORD_0'],
                'tri': m.indices.reshape(-1, 3), 'T': m.attrs['TANGENT'], 'ao': ao}
        if water:
            base['tex'] = bntx(STAGE2 / ('pm0881_00_00_water_%salb.bntx' % ('rare_' if rare else '')))
            base['nrm'] = bntx(STAGE2 / 'pm0881_00_00_water_nrm.bntx')[..., :2]
            base['nrm_so'] = (8.0, 8.0, offset[0], offset[1])
            base['spec'] = 0.6
        else:
            base['tex'] = bntx(STAGE2 / ('pm0881_00_00_body_a_%salb.bntx' % ('rare_' if rare else '')))
            base['nrm'] = bntx(STAGE2 / 'pm0881_00_00_body_a_nrm.bntx')[..., :2]
        out.append(base)
    return out


def ref_meshes():
    return stock_meshes(REF)


def stock_meshes(trmdl, log=print):
    """Stock model with its full IkCharacter inputs: layer-baked base colour (lym + BaseColorLayerN),
    tangent-space normal map, AO map and the per-material UV scale/offset. NonDirectional effect
    meshes (e.g. Blastoise's water jet, alpha-tested, 2 UV sets) are skipped."""
    model = zt.Model(str(trmdl))
    out = []
    for s in model.submeshes:
        mat = model.materials.get(s.material)
        if mat is None or mat.shader == 'NonDirectional' or 'smoke' in s.material:
            log('skip', s.name, s.material, mat.shader if mat else None)
            continue
        bc = mat.texture('BaseColorMap')
        if mat.shader != 'IkCharacter' and bc and Path(bc).is_file():
            # SV Standard/SSS: colours live in the albedo; the lym there drives other effects
            img = Image.fromarray((bntx(bc) * 255).astype(np.uint8), 'RGBA')
        else:
            img = zt.baked_base_color(mat)
        uv = s.attrs.get('TEXCOORD_0')
        if img is None or uv is None:
            continue
        so = np.array(mat.vec4.get('UVScaleOffset', (1, 1, 0, 0)), np.float32)
        uv = uv * so[:2] + so[2:4]
        m = {'P': s.attrs['POSITION'], 'N': s.attrs['NORMAL'], 'UV': uv, 'tri': s.indices.reshape(-1, 3),
             'tex': np.asarray(img.convert('RGBA'), np.float32) / 255.0}
        nm = mat.texture('NormalMap')
        if nm and Path(nm).is_file() and s.attrs.get('TANGENT') is not None and 'white' not in nm and 'black' not in nm:
            m['nrm'] = bntx(nm)[..., :2]
            m['T'] = s.attrs['TANGENT']
        ao = mat.texture('OcclusionMap') or mat.texture('AOMap')
        if ao and Path(ao).is_file() and 'white_msk' not in ao:
            m['ao'] = bntx(ao)[..., 0]
        log('part', s.name, s.material, 'uvso', so.tolist(), 'nrm' in m, 'ao' in m)
        out.append(m)
    return out


def views_for(meshes, size=(800, 800)):
    P = np.concatenate([m['P'] for m in meshes])
    lo, hi = P.min(0), P.max(0)
    res = {}
    for name, (yaw, pitch, zoom, tgt) in VIEWS.items():
        target = None if tgt is None else lo + (hi - lo) * np.array(tgt)
        cam = R.camera_for(P, yaw, pitch, zoom=zoom, target=target, radius=np.linalg.norm(hi - lo) / 2)
        res[name] = R.render(meshes, cam, size=size)
    return res


def main(argv):
    sets = argv or ['old', 'new', 'ref']
    built = {}
    for s in sets:
        if s == 'old':
            ms = mesh881_old()
        elif s == 'transfer':
            ms = mesh881_new(OUT / 'transfer_body_a_alb.png')
        elif s == 'new':
            T = np.load(OUT / 'vj-tangents.npy') if (OUT / 'vj-tangents.npy').is_file() else None
            ms = mesh881_new(NEWTEX / 'alb.png', NEWTEX / 'ao.png', NEWTEX / 'nrm.png', T)
        elif s == 'rare':
            ms = mesh881_new(NEWTEX / 'rare_alb.png', NEWTEX / 'ao.png')
        elif s == 'ref':
            ms = ref_meshes()
        elif s == 'water':
            ms = mesh881_water()
        elif s == 'waterrare':
            ms = mesh881_water(rare=True)
        elif s == 'stage':
            ms = mesh881_stage()
        elif s == 'stagerare':
            ms = mesh881_stage(rare=True)
        elif s == 'ref2':
            ms = stock_meshes(REF2)
        elif s == 'refneg':
            ms = ref_meshes()
            for m in ms:
                m['nrm_ysign'] = -1.0
        else:
            raise SystemExit('unknown set ' + s)
        built[s] = views_for(ms)
        for v, img in built[s].items():
            Image.fromarray(img).save(OUT / ('preview_%s_%s.png' % (s, v)))
        print('rendered', s, flush=True)
    for v in VIEWS:
        row = [built[s][v] for s in sets]
        canvas = Image.new('RGB', (800 * len(row), 830), (255, 255, 255))
        dr = ImageDraw.Draw(canvas)
        for i, (s, img) in enumerate(zip(sets, row)):
            canvas.paste(Image.fromarray(img), (800 * i, 30))
            dr.text((800 * i + 10, 8), {'old': '881 current (old UV + albedo)', 'new': '881 VJ (new UV + rebuilt textures)',
                                         'ref': 'Z-A Blastoise pm0009 (same renderer)', 'ref2': 'SV Torkoal pm0324 (same renderer)', 'refneg': 'Blastoise, normal Y flipped', 'stage': '881 VJ stage w18-vj-881-01 (as packaged)', 'stagerare': '881 VJ stage, rare', 'water': '881 VJ-02 water tank (stage w18-vj-881-02)', 'waterrare': '881 VJ-02 water tank, rare', 'transfer': '881 new UV, raw transfer',
                                         'rare': '881 VJ rare'}.get(s, s), fill=(0, 0, 0))
        canvas.save(OUT / ('compare_%s.png' % v))


if __name__ == '__main__':
    main(sys.argv[1:])






