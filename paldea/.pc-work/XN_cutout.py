"""XN: SV cut-out materials on Z-A's proven alpha-test template.
Stock evidence (za-root, all 18 uq models): no Z-A hair uses a cut-out (every hairstyle albedo alpha = 1.0, its
DiscardMaskMap is the shared black/white mask, DiscardValue_R/G/B/A unset). The stock cut-out is `pad02` (phone screen,
tr0015/tr0023): shader IkCharacter, Opaque, EnableAlphaTest True, BaseColorMap alpha tested against DiscardValue
(0.28 / 0.5), no DiscardMaskMap. W24 put SV's alpha-tested `hairup` (fringe/ponytail cards; Hair shader, DiscardValue
0.45, albedo alpha 79 % below 0.5) on the hairstyle template, which never cuts: opaque card edges = jagged hairline.
SV's eye glint (`eyelight` quads on `eye_lens`, white strip of the lens texture with an alpha fade) was collapsed
because an opaque body material drew it as a white patch; with an alpha test only the glint draws.
rebuild(): pad02's material (switches untouched) named as the SV material, with the SV material's own textures and
shading values copied in, DiscardValue from SV, emission layers off, layer mask black.
    XN_cutout.py hair  <trmtr overlay dir> <new name>                 hairup -> pad02 template
    XN_cutout.py glint <trmtr overlay dir> <trmbf source dir> <new name>   eye_lens -> pad02 + eyelight indices restored"""
import copy, hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
import W24_convert as V  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
TPL = V.za_path('ik_chara/model_uq/tr0015_00_ga_boss/tr0015_00.trmtr')
SVM = V.sv_path('chara/model_uq/tr0040_friend/tr0040_00.trmtr')
MDIR = 'ik_chara/model_uq/tr4003_00_friendxx'
SHARE_W, SHARE_B = V.SHARE_W, V.SHARE_B


def rebuild(conv, tpl, discard, unshaded=False):
    """conv: the W24-converted material (textures/values to keep); tpl: stock pad02."""
    m = copy.deepcopy(tpl)
    m['Name'] = conv['Name']
    own = {t['Name']: t['File'] for t in conv.get('Textures', [])}
    for t in m['Textures']:
        n = t['Name']
        if n in ('BaseColorMap', 'NormalMap', 'OcclusionMap', 'SpecularMaskMap') and n in own:
            t['File'] = own[n]
        elif n == 'LayerMaskMap':
            t['File'] = SHARE_B
        elif n not in ('LocalReflectionMap',):
            t['File'] = SHARE_W if 'Mask' in n or n in ('OcclusionMap', 'ShadowingColorMap') else t['File']
    cf = {f['Name']: f.get('Value') for f in conv.get('FloatParams', [])}
    for f in m['FloatParams']:
        n = f['Name']
        if n == 'DiscardValue':
            f['Value'] = discard
        elif n.startswith('EmissionIntensity'):
            f['Value'] = 0.0
        elif n.startswith('LayerMaskScale'):
            f['Value'] = 0.0
        elif cf.get(n) is not None and not n.startswith(('Discard', 'Emission')):
            f['Value'] = cf[n]
    cv = {v['Name']: v.get('Value') for v in conv.get('Vec4fParams', [])}
    for v in m['Vec4fParams']:
        n = v['Name']
        if n in ('BaseColor', 'ShadowingColor') and cv.get(n):
            v['Value'] = dict(cv[n])
        if unshaded and n == 'ShadowingColor':
            v['Value'] = dict(cv.get('BaseColor') or {'X': 1.0, 'Y': 1.0, 'Z': 1.0, 'W': 1.0}, W=0.0)
    m['IntParams'] = copy.deepcopy(conv.get('IntParams', m.get('IntParams', [])))   # keep the SV part's category
    sw = {x['Name']: x['Value'] for x in m['Shader'][0]['Values']}
    assert sw['EnableAlphaTest'] == 'True' and m['Shader'][0]['Name'] == 'IkCharacter'
    return m


def sv_discard(name):
    _, pm = V.toolkit()
    s = next(x for x in V.fb_json(SVM, pm.TRMTR)['Materials'] if x['Name'] == name)
    return float(next((f.get('Value') for f in s.get('FloatParams', []) if f['Name'] == 'DiscardValue'), 0.5) or 0.5)


def write_trmtr(src, root, target, discard, unshaded):
    _, pm = V.toolkit()
    tpl = next(x for x in V.fb_json(TPL, pm.TRMTR)['Materials'] if x['Name'] == 'pad02')
    rows = {}
    for p in sorted((src / 'romfs').rglob('*.trmtr')):
        member = p.relative_to(src / 'romfs').as_posix()
        doc = V.fb_json(p, pm.TRMTR)
        i = next(k for k, x in enumerate(doc['Materials']) if x['Name'] == target)
        doc['Materials'][i] = rebuild(doc['Materials'][i], tpl, discard, unshaded)
        raw = V.fb_bytes(doc, pm.TRMTR, p.name)
        dst = root / 'romfs' / member
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        back = next(x for x in V.fb_json(dst, pm.TRMTR)['Materials'] if x['Name'] == target)
        assert {f['Name']: f.get('Value') for f in back['FloatParams']}['DiscardValue'] == discard
        rows[member] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    return rows


def restore_eyelight(trmbf_src, root):
    """Copy SV's eyelight index bytes back (LOD0, LOD1) into the given set's buffers; lens stays collapsed."""
    from za_trinity import Table
    rows = {}
    for lod in ('', '_lod1'):
        member = f'{MDIR}/tr4003_00{lod}.trmbf'
        sh = Table.root((trmbf_src / f'tr4003_00{lod}.trmsh').read_bytes())
        buf = bytearray((trmbf_src / f'tr4003_00{lod}.trmbf').read_bytes())
        sv = V.sv_path(f'chara/model_uq/tr0040_friend/tr0040_00{lod}.trmbf').read_bytes()
        broot, sroot = Table.root(bytes(buf)), Table.root(sv)
        n = 0
        for i, mesh in enumerate(sh.tables(1)):
            if mesh.string(0).startswith('eyelight_mesh_shape'):
                for ib, sib in zip(broot.tables(1)[i].tables(0), sroot.tables(1)[i].tables(0)):
                    s, ln = ib.vector(0)
                    ss, sl = sib.vector(0)
                    assert ln == sl and not any(buf[s:s + ln])
                    buf[s:s + ln] = sv[ss:ss + sl]
                    n += 1
        assert n, lod
        dst = root / 'romfs' / member
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(bytes(buf))
        rows[member] = {'bytes': len(buf), 'sha256': hashlib.sha256(bytes(buf)).hexdigest()}
    return rows


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    assert (mode == 'hair' and len(sys.argv) == 4) or (mode == 'glint' and len(sys.argv) == 5), __doc__
    src, name = Path(sys.argv[2]), sys.argv[-1]
    root = PRIV / name
    assert not root.exists(), root
    if mode == 'hair':
        rows = write_trmtr(src, root, 'hairup', sv_discard('hairup'), False)
    else:
        rows = write_trmtr(src, root, 'eye_lens', 0.5, True)
        rows.update(restore_eyelight(Path(sys.argv[3]), root))
    (root / f'{name}.json').write_text(json.dumps({'source': str(src), 'mode': mode, 'files': rows}, indent=1),
                                      encoding='utf-8')
    print(root / f'{name}.json', list(rows))
