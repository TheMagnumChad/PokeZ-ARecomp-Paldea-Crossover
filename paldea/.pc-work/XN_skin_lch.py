"""XN: skin colour of W24 characters in CIE LCh (D65) under the skin-tone variants (read-only).
mean lit colour of each face_skin layer-1 region = f(albedo mean under the layer, SV constant):
  before   multiply                       c * A
  a        fitted blend (current -06)     c * A^(1-0.65)
  b        chroma-keeping blend           c * A^(1-ALPHA_B)
  c        hue-only                       before's L and C, hue of variant a
    XN_skin_lch.py [ALPHA_B]"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_convert as V, XN_texbake as TB  # noqa: E402

R = Path('D:/Games/Paldea/pc-agent-20261114/private/w24/chars3g-rel-03')
CHARS = {'Mom': 'tr0880_mother-tr0880_00', 'Nemona': 'tr0040_friend-tr0040_00', 'Arven': 'tr0070_senior-tr0070_00',
         'Iono': 'tr0240_electricity-tr0240_00', 'Geeta': 'tr0190_league-tr0190_00', 'Rika': 'tr0170_ground-tr0170_00',
         'Larry': 'tr0200_normal-tr0200_00', 'Grusha': 'tr0250_ice-tr0250_00', 'Kofu': 'tr0220_water-tr0220_00',
         'Raifort': None, 'Dendra': None, 'Clavell': 'tr0080_principal-tr0080_00'}
M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
WP = np.array([0.95047, 1.0, 1.08883])


def lab(lin):
    xyz = M @ np.asarray(lin, float) / WP
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def lch(lin):
    L, a, b = lab(lin)
    return np.array([L, np.hypot(a, b), np.degrees(np.arctan2(b, a)) % 360])


def from_lch(L, C, h):
    a, b = C * np.cos(np.radians(h)), C * np.sin(np.radians(h))
    fy = (L + 16) / 116
    f = np.array([fy + a / 500, fy, fy - b / 200])
    xyz = np.where(f ** 3 > 0.008856, f ** 3, (f - 16 / 116) / 7.787) * WP
    return np.linalg.solve(M, xyz)


def s2l(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def face(key, pm):
    man = json.loads((R / key / 'pack-manifest.json').read_text(encoding='utf-8'))
    new = man['template']['path'].split('/')[-2][:-1]
    md = R / key / 'romfs/ik_chara/model_uq' / new
    for m in V.fb_json(md / f'{new[:9]}.trmtr', pm.TRMTR)['Materials']:
        if m['Name'] != 'face_skin':
            continue
        tex = {t['Name']: t['File'] for t in m['Textures']}
        if '/' in tex.get('LayerMaskMap', '/'):
            return None
        A = TB.decode((md / tex['BaseColorMap']).read_bytes())[..., :3]
        Lm = TB.decode((md / tex['LayerMaskMap']).read_bytes())[..., 0]
        if Lm.shape != A.shape[:2]:
            Lm = TB.resize_mask(Lm, (A.shape[1], A.shape[0]))
        c = np.array([[v['Value'][ch] for ch in 'XYZ'] for v in m['Vec4fParams'] if v['Name'] == 'BaseColorLayer1'][0])
        return s2l(A)[Lm > 0.5].mean(0), c
    return None


def variants(A, c, alpha_b):
    before = c * A
    a = c * A ** 0.35
    b = c * A ** (1 - alpha_b)
    Lb, Cb, _ = lch(before)
    c_ = np.clip(from_lch(Lb, Cb, lch(a)[2]), 0, None)
    return {'before': before, 'a (-06)': a, f'b (alpha {alpha_b})': b, 'c hue-only': c_}


if __name__ == '__main__':
    alpha_b = float(sys.argv[1]) if len(sys.argv) > 1 else 0.35
    _, pm = V.toolkit()
    keys = {}
    for p in R.glob('*/pack-manifest.json'):
        d = json.loads(p.read_text(encoding='utf-8'))
        if not d.get('base') and d.get('name') in ('Raifort', 'Dendra') and d['name'] not in keys:
            keys[d['name']] = d['key']
    for name, key in CHARS.items():
        key = key or keys.get(name)
        r = face(key, pm) if key else None
        if r is None:
            print(f'{name:8s} no pack-local face layer'); continue
        out = ' | '.join(f'{k} L{v[0]:5.1f} C{v[1]:5.1f} h{v[2]:5.1f}' for k, v in ((k, lch(x)) for k, x in variants(*r, alpha_b).items()))
        print(f'{name:8s} {out}')
    print('SV player portraits (sRGB medians, UI light), LCh:')
    for k, s in (('fair', [1.0, 0.86, 0.81]), ('light', [0.99, 0.80, 0.71]), ('tan', [0.90, 0.64, 0.57]), ('dark', [0.64, 0.46, 0.44])):
        v = lch(s2l(s)); print(f'  {k:6s} L{v[0]:5.1f} C{v[1]:5.1f} h{v[2]:5.1f}')
