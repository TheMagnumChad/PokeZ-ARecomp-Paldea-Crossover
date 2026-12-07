"""XN: native test of the stock hair variant with cut-out + hair specular for SV hair cards (Nemona only).
Stock tr0005 `hairstyle` (IkCharacter: BaseColorMultiply, EnableAlphaTest, EnableHairSpecular) cuts through a
DiscardMaskMap against DiscardValue_R/G/B/A; every stock hair uses a black/white shared mask with the values unset, so
the test direction is unknown. Two layers, one per direction, so one queue pass answers it:
  a: mask R = SV albedo alpha,      DiscardValue_R 0.45   (right if the engine discards mask < value)
  b: mask R = 1 - SV albedo alpha,  DiscardValue_R 0.55   (right if the engine discards mask > value)
G/B/A = 0 with their values unset, so they discard nothing either way. The hairup material of xn-chars-all-01's
material file is rebuilt on the template (own textures and shading values); everything else in the file is unchanged.
    XN_haircard.py build a|b   -> private/xn-haircard-a|b (+ json, VH form)"""
import copy, hashlib, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
import W24_convert as V  # noqa: E402
import XN_texbake as TB  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
BASE = PRIV / 'xn-chars-all-01/romfs'
MDIR = 'ik_chara/model_uq/tr4003_00_friendxx'
TPL = V.za_path('ik_chara/model_uq/tr0005_00_president/tr0005_00.trmtr')
VALUE = {'a': 0.45, 'b': 0.55}


def template(pm):
    for m in V.fb_json(TPL, pm.TRMTR)['Materials']:
        sw = {v['Name']: v['Value'] for v in m['Shader'][0]['Values']}
        if sw.get('EnableAlphaTest') == 'True' and sw.get('EnableHairSpecular') == 'True':
            return m
    raise SystemExit('no alpha-test + hair-specular hairstyle in tr0005')


def rebuild(conv, tpl, mask_file, value):
    m = copy.deepcopy(tpl)
    m['Name'] = conv['Name']
    own = {t['Name']: t['File'] for t in conv['Textures']}
    for t in m['Textures']:
        if t['Name'] == 'DiscardMaskMap':
            t['File'] = mask_file
        elif t['Name'] in ('BaseColorMap', 'NormalMap', 'OcclusionMap', 'SpecularMaskMap') and t['Name'] in own:
            t['File'] = own[t['Name']]
        elif t['Name'] == 'LayerMaskMap':
            t['File'] = V.SHARE_B
    cf = {f['Name']: f.get('Value') for f in conv['FloatParams']}
    for f in m['FloatParams']:
        n = f['Name']
        if n.startswith('DiscardValue'):
            f['Value'] = value if n == 'DiscardValue_R' else 0.0
        elif n.startswith('LayerMaskScale'):
            f['Value'] = 0.0
        elif cf.get(n) is not None and not n.startswith('Emission'):
            f['Value'] = cf[n]
    cv = {v['Name']: v.get('Value') for v in conv['Vec4fParams']}
    for v in m['Vec4fParams']:
        if v['Name'] in ('BaseColor', 'ShadowingColor') and cv.get(v['Name']):
            v['Value'] = dict(cv[v['Name']])
    m['IntParams'] = copy.deepcopy(conv.get('IntParams', m.get('IntParams', [])))
    assert any(f['Name'] == 'DiscardValue_R' for f in m['FloatParams'])
    return m


if __name__ == '__main__':
    assert sys.argv[1:2] == ['build'] and sys.argv[2:3] and sys.argv[2] in VALUE, __doc__
    kind = sys.argv[2]
    root = PRIV / f'xn-haircard-{kind}'
    assert not root.exists(), root
    _, pm = V.toolkit()
    tpl = template(pm)
    rows = {}
    alb_file = None
    for f in ('tr4003_00.trmtr', 'tr4003_00_00.trmtr'):
        doc = V.fb_json(BASE / MDIR / f, pm.TRMTR)
        i = next(k for k, m in enumerate(doc['Materials']) if m['Name'] == 'hairup')
        conv = doc['Materials'][i]
        alb_file = next(t['File'] for t in conv['Textures'] if t['Name'] == 'BaseColorMap')
        mask_file = f'tr4003_00_hairup_x{kind}m.bntx'
        doc['Materials'][i] = rebuild(conv, tpl, mask_file, VALUE[kind])
        raw = V.fb_bytes(doc, pm.TRMTR, f)
        dst = root / 'romfs' / MDIR / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
    alb_raw = (BASE / MDIR / alb_file).read_bytes() if (BASE / MDIR / alb_file).is_file() else \
        (PRIV / 'w24/chars3g-rel-03/tr0040_friend-tr0040_00/romfs' / MDIR / alb_file).read_bytes()
    a = TB.decode(alb_raw)[..., 3]
    mask = np.zeros(a.shape + (4,), np.float32)
    mask[..., 0] = a if kind == 'a' else 1 - a
    raw_m, iname = TB.rename_unique(TB.encode_like(alb_raw, mask), f'x{kind}m')
    back = TB.decode(raw_m)[..., 0]
    assert float(np.abs(back - mask[..., 0]).mean()) < 0.05, 'mask encode error'
    (root / 'romfs' / MDIR / mask_file).write_bytes(raw_m)
    for p in (root / 'romfs').rglob('*'):
        if p.is_file():
            b = p.read_bytes()
            rows[p.relative_to(root / 'romfs').as_posix()] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    (root / f'xn-haircard-{kind}.json').write_text(json.dumps({'files': rows, 'direction': kind,
                                                               'discard_value_r': VALUE[kind], 'mask_name': iname},
                                                              indent=1), encoding='utf-8')
    print(root, len(rows), 'files; mask', iname, 'cut fraction', round(float((mask[..., 0] < VALUE[kind]).mean() if kind == 'a' else (mask[..., 0] > VALUE[kind]).mean()), 3))
