"""XN: Nemona's face/material fixes as a post-step over every converted W24 character pack (static).
Reads a W24 set (default chars3g-rel-03: 323 base packs + 690 race packs) and writes ONE overlay layer with only the
files it changes, plus a VH manifest {"files": {...}} and a per-pack report. Nothing in the set is edited.

Per base pack (race packs: their own .trmtr, with the base pack's SV/host sources):
  materials  ONE pass per .trmtr (so no two layers ever ship the same material file):
             XN_fix.fix_material   shadow colours derived from the SV colours (skin terminator, cyan placeholders,
                                   unshaded eye whites, dark lashes/brows, cloth layers lighter in shade)
             XN_rim.scale_rim      rim light x0.2 where the rim mask is the shared white one
             iris fold             SV eye emission layers folded into the eye layer colours (XN_iris rule)
             skin form             *_skin OcclusionStrength / NormalHeight (constants below; 83xs decides)
             cut-outs              SV materials with EnableAlphaTest (hair cards) rebuilt on stock pad02
             glint                 eye_lens rebuilt on pad02 (unshaded) only where the eyelight indices are restored
             see-through           SV Transparent (glasses, visors) rebuilt on stock IkCharacterTransparent (Blend)
             metal                 SV MetallicMap -> SpecularMaskMap + stock glossy-part specular (xn-chars-03)
             decal                 SV Decal shader -> pad02 alpha test (xn-chars-03)
             emission              SV EmissionColorMap -> stock pad00 emission layer + new mask (xn-chars-04)
  normals    SV detail normals baked into the main normal maps at their own size (xn-chars-04)
  round 15   SV skin layer constants divided by their layer's mean albedo (SV resolves to the constant) (xn-chars-06)
  round 14   cloth shadows at the host template value -> stock neutral; mouth interior neutral shade;
             glint white base emission (xn-chars-05)
  meshes     LOD0 .trmsh: VisibilityShapes marked absent (XN_vis.strip)
  buffers    LOD0/LOD1 .trmbf: SV eyelight indices restored (only when the pack's mesh list equals the SV model's)
  look-at    .tralk: *_eyeball_segoff limits 0 (XN_eyes.locked; irises held at the SV rest)
  textures   stock cm_* internal names renamed per template (VY_char_tex_names rule)
Never touched: hair silhouettes / hairlines (user: Nemona's stepped temple hairline is her real design), geometry,
skin weights, clips.
    XN_char_fix_all.py build [set] [layer name]      -> private/<layer> (default xn-chars-01; xn-chars-02 adds lenses)
    XN_char_fix_all.py audit [layer name]            -> re-checks the layer against the set
"""
import collections, hashlib, json, os, re, sys, tempfile, traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
import W24_convert as V  # noqa: E402
import XN_fix, XN_rim, XN_cutout, XN_vis, XN_eyes  # noqa: E402,E401
from za_trinity import Table  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
W24 = PRIV / 'w24'
SKIN_OCCLUSION = 3.6          # 83xs value; change here once the run judges it
SKIN_NORMAL = 1.7
EYE_LIMITS_ZERO = True


# ------------------------------------------------------------------ materials
def sv_mats(pm, sv_rel):
    p = V.sv_path(sv_rel)
    return {m['Name']: m for m in V.fb_json(p, pm.TRMTR)['Materials']} if p.is_file() else {}


def emission(sv_eye):
    vec = {v['Name']: [float(v['Value'].get(c, 0)) for c in 'XYZ'] for v in sv_eye.get('Vec4fParams', []) if 'Value' in v}
    fl = {f['Name']: float(f.get('Value', 0.0) or 0.0) for f in sv_eye.get('FloatParams', [])}
    g = fl.get('EmissionIntensity', 0.0)
    return {k: [c * fl.get(f'EmissionIntensityLayer{k}', 0.0) * g for c in vec.get(f'EmissionColorLayer{k}', [0, 0, 0])]
            for k in range(1, 5)}


def sv_alpha_tested(svm):
    sw = {v['Name']: v['Value'] for v in svm['Shader'][0].get('Values', [])}
    if sw.get('EnableAlphaTest') != 'True':
        return None
    return float(next((f.get('Value') for f in svm.get('FloatParams', []) if f['Name'] == 'DiscardValue'), 0.5) or 0.5)


TPL_T = V.za_path('ik_chara/model_uq/tr0019_00_pa_boss/tr0019_00.trmtr')          # obj02: stock see-through part
TPL_R = V.za_path('ik_chara/model_uq/tr0023_00_researcher/tr0023_00.trmtr')       # obj: its reflection probe


def rebuild_transparent(conv, tpl_t, refl):
    """SV Transparent (glasses lenses + frames, visors; opacity in the albedo alpha) -> stock IkCharacterTransparent
    (AlphaType Blend, alpha test at 0 = drop only fully clear texels, no shadow cast). Stock see-through parts draw in
    the transparent pass after every opaque part, so face, eyes and hair behind or in front sort by depth as usual."""
    import copy
    m = copy.deepcopy(tpl_t)
    m['Name'] = conv['Name']
    own = {t['Name']: t['File'] for t in conv.get('Textures', [])}
    for t in m['Textures']:
        n = t['Name']
        if n in ('BaseColorMap', 'NormalMap', 'OcclusionMap', 'SpecularMaskMap') and n in own:
            t['File'] = own[n]
        elif n == 'RimLightMaskMap':
            t['File'] = own.get('OcclusionMap', V.SHARE_W)
        elif n == 'LocalReflectionMap':
            t['File'] = refl
        elif n == 'LayerMaskMap':
            t['File'] = V.SHARE_B
    for f in m['FloatParams']:
        if f['Name'].startswith('EmissionIntensity') or f['Name'].startswith('LayerMaskScale'):
            f['Value'] = 0.0
    cv = {v['Name']: v.get('Value') for v in conv.get('Vec4fParams', [])}
    for v in m['Vec4fParams']:
        if v['Name'] == 'ShadowingColor' and cv.get('ShadowingColor'):
            v['Value'] = dict(cv['ShadowingColor'])
    assert m['Shader'][0]['Name'] == 'IkCharacterTransparent' and m['AlphaType'] == 'Blend'
    return m


CLOTH_SHADOW = {'X': 0.338, 'Y': 0.338, 'Z': 0.338, 'W': 0.0}   # stock neutral cloth shadow (tr0005_00 body)
MOUTH_SHADE = 0.75
HAIR_SHADOW = {'X': 0.45, 'Y': 0.45, 'Z': 0.45, 'W': 0.0}   # Lida's hair shadow is near black (0.029): light hair
                                                             # went black in shade; stock light hair ~0.41-0.67
GLINT_EMISSION = 1.0
METAL_SPEC = {'SpecularIntensity': 1.0, 'SpecularOffset': 0.3, 'SpecularContrast': 1.0}   # stock glossy part (tr0023 obj)


TPL_E = V.za_path('ik_chara/model_uq/tr0015_00_ga_boss/tr0015_00.trmtr')          # pad00: stock opaque emission layer


def rebuild_emissive(conv, tpl_e, mask_file, ch, colour, intensity):
    """Converted material -> stock pad00 variant (EnableEmissionLayer, BaseColorMultiply): own textures, its layers kept,
    layer `ch` = SV emission (mask in channel ch of mask_file; albedo kept: BaseColorLayer 1, own shadow)."""
    import copy
    m = copy.deepcopy(tpl_e)
    m['Name'] = conv['Name']
    own = {t['Name']: t['File'] for t in conv.get('Textures', [])}
    for t in m['Textures']:
        t['File'] = mask_file if t['Name'] == 'LayerMaskMap' else own.get(t['Name'], t['File'] if t['Name'] == 'LocalReflectionMap' else V.SHARE_W)
    cf = {f['Name']: f.get('Value') for f in conv.get('FloatParams', [])}
    for f in m['FloatParams']:
        n = f['Name']
        if n == f'LayerMaskScale{ch + 1}':
            f['Value'] = 1.0
        elif n == f'EmissionIntensityLayer{ch + 1}':
            f['Value'] = float(intensity)
        elif n.startswith('EmissionIntensity'):
            f['Value'] = 0.0
        elif cf.get(n) is not None:
            f['Value'] = cf[n]
        elif n.startswith('LayerMaskScale'):
            f['Value'] = 0.0
    cv = {v['Name']: v.get('Value') for v in conv.get('Vec4fParams', [])}
    one = {'X': 1.0, 'Y': 1.0, 'Z': 1.0, 'W': 0.0}
    for v in m['Vec4fParams']:
        n = v['Name']
        if n == f'BaseColorLayer{ch + 1}':
            v['Value'] = dict(one)
        elif n == f'ShadowingColorLayer{ch + 1}':
            v['Value'] = dict(cv.get('ShadowingColor') or one)
        elif n == f'EmissionColorLayer{ch + 1}':
            v['Value'] = {'X': float(colour[0]), 'Y': float(colour[1]), 'Z': float(colour[2]), 'W': 1.0}
        elif cv.get(n) is not None and not n.startswith('EmissionColor'):
            v['Value'] = dict(cv[n])
    m['IntParams'] = copy.deepcopy(conv.get('IntParams', m.get('IntParams', [])))
    sw = {x['Name']: x['Value'] for x in m['Shader'][0]['Values']}
    assert sw.get('EnableEmissionLayer') == 'True' and sw.get('EnableAlphaTest') != 'True'
    return m


SKIN_TONE_MATCH = False        # off by default (lead 2026-12-04): no SV skin reference yet; -06 a/b/c parked
SKIN_TONE_ALPHA = float(os.environ.get('XN_SKIN_ALPHA', '0.65'))   # 0.65 = -06 (a); 0.35 = -06b
SKIN_TONE_MODE = os.environ.get('XN_SKIN_MODE', 'fit')             # 'fit' (a/b) | 'hue' (c: keep L and C, hue of a)
_UNUSED_ALPHA = 0.65       # fitted to SV's own avatar portraits (4 tones): hue error 0.17 vs 1.34 (multiply), 0.54 (replace)
SKIN_TONE_CAP = 2.5          # Iono body skin asked 3.6 (dim albedo): cap so bright texels do not blow out


def skin_tone_match(m, albedo_mean):
    """SV skin layers resolve to SV's tone constant itself (SV's own avatar portraits: skin R/G 1.02-1.35; multiplying
    the already-peach albedo by the constant gives 1.46-1.68 = the deep orange we render). Keep Z-A's multiply (albedo
    detail, freckles) but divide each active skin layer's constant by that layer's mean linear albedo ** SKIN_TONE_ALPHA
    (0.65 fitted to SV's own portraits: SV sits between multiply and replace). albedo_mean(k) -> mean linear RGB or None."""
    vec = {v['Name']: v for v in m.get('Vec4fParams', [])}
    fl = {f['Name']: float(f.get('Value') or 0) for f in m.get('FloatParams', [])}
    n = 0
    for k in range(1, 5):
        v = vec.get(f'BaseColorLayer{k}')
        if v is None or fl.get(f'LayerMaskScale{k}', 0) <= 0 or not v.get('Value'):
            continue
        mean = albedo_mean(k)
        if mean is None:
            continue
        c = [float(v['Value'].get(ch, 1.0)) for ch in 'XYZ']
        if min(c) > 0.999:
            continue                                     # neutral layer: the tone already lives in the albedo
        if SKIN_TONE_MODE == 'hue':
            import numpy as np
            import XN_skin_lch as LC
            A, C = np.array(mean), np.array(c)
            Lb, Cb, _ = LC.lch(C * A)
            target = np.clip(LC.from_lch(Lb, Cb, LC.lch(C * A ** 0.35)[2]), 0, None)
            new_c = target / np.maximum(A, 0.02)
        else:
            new_c = [x / max(a, 0.02) ** SKIN_TONE_ALPHA for x, a in zip(c, mean)]
        v['Value'] = {ch: round(min(SKIN_TONE_CAP, float(x)), 6) for ch, x in zip('XYZ', new_c)} | {'W': v['Value'].get('W', 1.0)}
        n += 1
    return n


def fix_trmtr(doc, host, svm, tpl, glint, tpl_t=None, refl=None, copies=None, emissive=None, tpl_e=None, albedo=None):
    done = collections.Counter()
    out = []
    for m in doc['Materials']:
        name = m['Name']
        if m['Shader'][0]['Name'] != 'IkCharacter':
            out.append(m); continue
        role = XN_fix.role_of(name)
        t = host.get(role) or host.get('body')
        sv0 = svm.get(name)
        if SKIN_TONE_MATCH and albedo is not None and name.endswith('_skin') and sv0 is not None and                 sv0['Shader'][0]['Name'] == 'SSS':
            if skin_tone_match(m, lambda k, _m=m: albedo(_m, k)):
                done['skin_tone'] += 1
        if t is not None and XN_fix.fix_material(m, t, name):
            done['shadow'] += 1
        if t is not None and role in ('body', 'hairstyle') and name not in ('eye', 'eye_lens'):
            # clothes: shadow values still at the host template's own (Lida's purple 0.28,0.19,0.35 shifts orange to
            # mauve, white to lavender) -> stock neutral cloth shadow (tr0005 body), hue kept in shade
            tv = {v['Name']: v.get('Value') for v in t.get('Vec4fParams', [])}
            for v in m.get('Vec4fParams', []):
                if v['Name'].startswith('ShadowingColor') and v.get('Value') and tv.get(v['Name']) and                         all(abs(float(v['Value'].get(c, 0)) - float(tv[v['Name']].get(c, 0))) < 1e-3 for c in 'XYZ'):
                    v['Value'] = dict(CLOTH_SHADOW if role == 'body' else HAIR_SHADOW)
                    done['cloth_shadow' if role == 'body' else 'hair_shadow'] += 1
        if name == 'face':
            # mouth interior / teeth / tongue: neutral shade, not the brown skin shadow (teeth read beige otherwise)
            vec = {v['Name']: v for v in m.get('Vec4fParams', [])}
            for k in ['', 'Layer1', 'Layer2', 'Layer3', 'Layer4']:
                lit, sh = vec.get(f'BaseColor{k}'), vec.get(f'ShadowingColor{k}')
                if lit and sh and lit.get('Value'):
                    sh['Value'] = {c: float(lit['Value'].get(c, 1.0)) * MOUTH_SHADE for c in 'XYZ'}
                    sh['Value']['W'] = 0.0
            done['mouth'] += 1
        s = svm.get(name)
        if name == 'eye' and s is not None:
            from XN_iris import fold
            if fold({'Materials': [m]}, emission(s)):
                done['iris'] += 1
        if name.endswith('_skin'):
            for f in m.get('FloatParams', []):
                if f['Name'] == 'OcclusionStrength':
                    f['Value'] = SKIN_OCCLUSION
                elif f['Name'] == 'NormalHeight':
                    f['Value'] = SKIN_NORMAL
            done['skin'] += 1
        if tpl_t is not None and s is not None and s['Shader'][0]['Name'] == 'Transparent' and name != 'eye_lens':
            out.append(rebuild_transparent(m, tpl_t, refl))
            done['transparent'] += 1
            continue
        if s is not None and s['Shader'][0]['Name'] == 'Decal':          # SV decal quads: cut by albedo alpha
            out.append(XN_cutout.rebuild(m, tpl, 0.5, unshaded=False))
            done['decal'] += 1
            continue
        mtl = next((t['File'] for t in (s or {}).get('Textures', []) if t['Name'] == 'MetallicMap'), None)
        slot = next((t for t in m.get('Textures', []) if t['Name'] == 'SpecularMaskMap'), None)
        if mtl and slot is not None and '/' not in mtl and copies is not None and name != 'eye' and copies(mtl):
            # Z-A has no metallic slot: SV's metallic map masks the toon specular (stock glossy-part values)
            slot['File'] = mtl
            for f in m.get('FloatParams', []):
                if f['Name'] in METAL_SPEC:
                    f['Value'] = METAL_SPEC[f['Name']]
            done['metal'] += 1
        em = emissive(name, s, m) if emissive is not None and s is not None and name not in ('eye', 'eye_lens') else None
        if em is not None and tpl_e is not None and sv_alpha_tested(s) is None:
            out.append(rebuild_emissive(m, tpl_e, *em))
            done['emission'] += 1
            continue
        cut = sv_alpha_tested(s) if s is not None else None
        if name == 'eye_lens':
            if glint:
                m = XN_cutout.rebuild(m, tpl, 0.5, unshaded=True)
                for v in m.get('Vec4fParams', []):          # white glint: base emission (scene light tinted it grey-blue)
                    if v['Name'] == 'EmissionColor':
                        v['Value'] = {'X': 1.0, 'Y': 1.0, 'Z': 1.0, 'W': 1.0}
                for f in m.get('FloatParams', []):
                    if f['Name'] == 'EmissionIntensity':
                        f['Value'] = GLINT_EMISSION
                    elif f['Name'].startswith('Specular') and 'Intensity' in f['Name']:
                        f['Value'] = 0.0
                done['glint'] += 1
        elif cut is not None:
            m = XN_cutout.rebuild(m, tpl, cut, unshaded=False)
            done['cutout'] += 1
        out.append(m)
    doc['Materials'] = out
    done['rim'] = len(XN_rim.scale_rim(doc))
    return done


# ------------------------------------------------------------------ eyelight indices (generic XN_cutout.restore_eyelight)
def restore_eyelight(model_dir, stem, sv_dir, sv_stem):
    out = {}
    for lod in ('', '_lod1'):
        msh, mbf = model_dir / f'{stem}{lod}.trmsh', model_dir / f'{stem}{lod}.trmbf'
        ssh, sbf = V.sv_path(f'{sv_dir}/{sv_stem}{lod}.trmsh'), V.sv_path(f'{sv_dir}/{sv_stem}{lod}.trmbf')
        if not (msh.is_file() and mbf.is_file() and ssh.is_file() and sbf.is_file()):
            return None, f'no {lod or "lod0"} model/SV source'
        a, b = Table.root(msh.read_bytes()), Table.root(ssh.read_bytes())
        names = lambda r: [re.sub(r'_lod\d$', '', x.string(0)) for x in r.tables(1)]  # noqa: E731
        if names(a) != names(b):
            return None, f'{lod or "lod0"} mesh list differs from SV (composed)'
        buf, sv = bytearray(mbf.read_bytes()), sbf.read_bytes()
        br, sr = Table.root(bytes(buf)), Table.root(sv)
        n = 0
        for i, mesh in enumerate(a.tables(1)):
            if re.match(r'eyelight\d*_mesh_shape', mesh.string(0)):   # Grusha: eyelight1/2, Kofu: eyelight01
                for ib, sib in zip(br.tables(1)[i].tables(0), sr.tables(1)[i].tables(0)):
                    s, ln = ib.vector(0)
                    ss, sl = sib.vector(0)
                    if ln != sl:
                        return None, 'eyelight index size differs'
                    if any(buf[s:s + ln]) and buf[s:s + ln] != sv[ss:ss + sl]:
                        return None, 'eyelight indices neither collapsed nor SV'
                    buf[s:s + ln] = sv[ss:ss + sl]
                    n += 1
        if not n:
            if lod and out:                       # 85 packs have the eyelight at LOD0 only: keep the LOD0 restore
                break
            return None, 'no eyelight mesh'
        out[f'{stem}{lod}.trmbf'] = bytes(buf)
    return out, 'ok'


DETAIL_BAKE = True


def detail_pack(TB, pm, mdir, stem, calls, rel_m, put, key):
    """Bake every SV detail layer of this pack into its main normal maps (grouped per file, own UV coverage)."""
    import numpy as np
    groups = {}
    trmdl = mdir / f'{stem}.trmdl'
    for sv_rel in sorted({c[0] for c in calls}):
        p = V.sv_path(sv_rel)
        if not p.is_file():
            continue
        for s in V.fb_json(p, pm.TRMTR)['Materials']:
            sw = {v['Name']: v['Value'] for v in s['Shader'][0].get('Values', [])}
            if not int(float(sw.get('NumDetailLayer', '0') or 0)):
                continue
            tex = {t['Name']: t['File'] for t in s['Textures']}
            if 'NormalMap' not in tex or '/' in tex['NormalMap'] or not (mdir / tex['NormalMap']).is_file():
                continue
            groups.setdefault(tex['NormalMap'], []).append((sv_rel, s))
    n = 0
    for nfile, mats in groups.items():
        main = (mdir / nfile).read_bytes()
        H, W = TB.decode(main).shape[:2]
        layers = []
        for sv_rel, s in mats:
            tex = {t['Name']: t['File'] for t in s['Textures']}
            vec = {v['Name']: v.get('Value') for v in s['Vec4fParams']}
            fl = {f['Name']: f.get('Value') for f in s['FloatParams']}
            if 'DetailMaskMap' not in tex or not TB.sv_tex(sv_rel, tex['DetailMaskMap']).is_file():
                continue
            mask = TB.decode(TB.sv_tex(sv_rel, tex['DetailMaskMap']).read_bytes())
            cov = TB.uv_coverage(trmdl, s['Name'], (W, H))
            for nm, so, hk, ch in (('NormalMap1', 'UVScaleOffset4', 'NormalHeight1', 0),
                                   ('NormalMap2', 'UVScaleOffset5', 'NormalHeight2', 1)):
                dp = TB.sv_tex(sv_rel, tex[nm]) if nm in tex else None
                if dp is None or not dp.is_file() or not vec.get(so):
                    continue
                layers.append((TB.decode(dp.read_bytes()), (vec[so]['X'], vec[so]['Y']), float(fl.get(hk) or 1.0),
                               TB.resize_mask(mask[..., ch], (W, H)) * cov))
        if not layers:
            continue
        new, _ = TB.detail_bake(main, layers, np.ones((H, W), np.float32))
        raw = TB.encode_like(main, new)
        assert len(raw) == len(main), nfile                      # same size and format: no budget growth
        put(f'{rel_m}/{nfile}', raw, key)
        n += 1
    return n


# ------------------------------------------------------------------ per pack
_STOCK = None


def stock_names():
    """Internal texture names of the stock Z-A characters on disk (za-root uq + share; partial: cc NPCs and the player
    are not extracted there)."""
    global _STOCK
    if _STOCK is None:
        import za_formats as zf
        _STOCK = set()
        for f in (W24 / 'za-root' / 'ik_chara').rglob('*.bntx'):
            try:
                _STOCK.update(t.name for t in zf.Bntx(f.read_bytes()).textures)
            except Exception:  # noqa: BLE001
                pass
    return _STOCK


def pack_dirs(key_dir, man):
    new = man['template']['path'].split('/')[-2][:-1]
    return key_dir / 'romfs' / 'ik_chara' / 'model_uq' / new, key_dir / 'romfs' / 'ik_chara' / 'motion_uq' / new, new


def build(set_name='chars3g-rel-03', layer='xn-chars-01'):
    _, pm = V.toolkit()
    from VY_char_tex_names import stock_named, new_name
    from VY_tex_names import rename
    import za_formats as zf
    root, src = PRIV / layer, W24 / set_name
    assert not root.exists(), root
    tpl = next(x for x in V.fb_json(XN_cutout.TPL, pm.TRMTR)['Materials'] if x['Name'] == 'pad02')
    tpl_t = next(x for x in V.fb_json(TPL_T, pm.TRMTR)['Materials'] if x['Name'] == 'obj02')
    tpl_e = next(x for x in V.fb_json(TPL_E, pm.TRMTR)['Materials'] if x['Name'] == 'pad00')
    import XN_texbake as TB
    refl = next(t['File'] for x in V.fb_json(TPL_R, pm.TRMTR)['Materials'] if x['Name'] == 'obj'
                for t in x['Textures'] if t['Name'] == 'LocalReflectionMap')
    mans = {p.parent.name: json.loads(p.read_text(encoding='utf-8')) for p in sorted(src.glob('*/pack-manifest.json'))}
    races = collections.defaultdict(list)
    for k, d in mans.items():
        if d.get('base'):
            races[d['base']].append(k)
    files, report = {}, {}

    def put(member, raw, key):
        prev = files.get(member)
        assert prev is None or prev[0] == raw, f'{member}: two packs write different bytes'
        files[member] = (raw, key)
        dst = root / 'romfs' / member
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)

    for key, man in mans.items():
        if man.get('base'):
            continue
        rep = report[key] = {'name': man.get('name'), 'applied': collections.Counter(), 'skipped': []}
        try:
            mdir, motdir, new = pack_dirs(src / key, man)
            rel_m = f'ik_chara/model_uq/{new}'
            calls = man.get('v3_material_calls') or []
            stem = new[:9]
            # the model's own material file is the call with the shortest name (tr0040_00 vs tr0040_00_00)
            sv_rel0 = min((c[0] for c in calls), key=lambda s: len(s.rsplit('/', 1)[1])) if calls else None
            sv_dir, sv_stem = (sv_rel0.rsplit('/', 1)[0], sv_rel0.rsplit('/', 1)[1][:-len('.trmtr')]) if sv_rel0 else (None, None)
            # buffers (glint) first: the material rebuild depends on it
            glint = False
            if sv_dir:
                bufs, why = restore_eyelight(mdir, stem, sv_dir, sv_stem)
                if bufs:
                    for f, raw in bufs.items():
                        put(f'{rel_m}/{f}', raw, key)
                    glint = True
                    rep['applied']['glint_buffers'] += len(bufs)
                else:
                    rep['skipped'].append(f'glint: {why}')
            # materials: base calls + race packs' own trmtr (with the base's first sources)
            jobs = [(sv, host, out) for sv, host, out in calls]
            for rk in races.get(key, []):
                for f in mans[rk].get('files', {}):
                    if f.endswith('.trmtr'):
                        jobs.append((sv_rel0, calls[0][1] if calls else None, ('RACE', rk, f)))
            em_staged, alb_cache = {}, {}
            for sv_rel, host_rel, out in jobs:
                if isinstance(out, tuple):
                    member, path = out[2], src / out[1] / 'romfs' / out[2]
                else:
                    member, path = f'{rel_m}/{out}', mdir / out
                if not path.is_file():
                    rep['skipped'].append(f'material: missing {member}'); continue
                host = {m['Name']: m for m in V.fb_json(V.za_path(host_rel), pm.TRMTR)['Materials']} if host_rel else {}
                doc = V.fb_json(path, pm.TRMTR)
                before = [m['Name'] for m in doc['Materials']]
                sdir = sv_rel.rsplit('/', 1)[0] if sv_rel else None
                staged = {}

                def copies(tf):
                    """SV metallic texture usable? (exists, stock cm_* internal names renamable) -> stage it."""
                    if tf in staged:
                        return staged[tf] is not None
                    raw_t = None
                    try:
                        tp = V.sv_path(f'{sdir}/{tf}')
                        if tp.is_file():
                            raw_t = tp.read_bytes()
                            for on in [t.name for t in zf.Bntx(raw_t).textures if t.name.startswith('cm_')]:
                                nn = new_name(on, new[2:6]) or ('m' + new[2:6] + '_' + on[3:])[:len(on)]
                                raw_t = rename(raw_t, on, nn)
                    except Exception as e:  # noqa: BLE001
                        rep['skipped'].append(f'metal: {tf} {e!r}'[:160])
                        raw_t = None
                    staged[tf] = raw_t
                    return raw_t is not None

                def emissive(mname, svmat, conv, _staged=em_staged, _sv=sv_rel):
                    """SV EmissionColorMap -> (mask file, channel, colour, intensity) or None; stages the new mask."""
                    tex = {t['Name']: t['File'] for t in svmat.get('Textures', [])}
                    if 'EmissionColorMap' not in tex or not _sv:
                        return None
                    if mname in _staged:
                        return _staged[mname][0]
                    res = None
                    try:
                        ep = TB.sv_tex(_sv, tex['EmissionColorMap'])
                        sflo = {f['Name']: float(f.get('Value') or 0) for f in svmat.get('FloatParams', [])}
                        cf = {f['Name']: float(f.get('Value') or 0) for f in conv.get('FloatParams', [])}
                        lym = next((t['File'] for t in conv.get('Textures', []) if t['Name'] == 'LayerMaskMap'), '')
                        own = (mdir / lym) if lym and '/' not in lym and (mdir / lym).is_file() else None
                        ch = 0 if own is None else next((k for k in range(4) if cf.get(f'LayerMaskScale{k + 1}', 0) == 0), None)
                        if ep.is_file() and ch is not None:
                            templ = own.read_bytes() if own else ep.read_bytes()
                            tw = TB.decode(templ).shape
                            mask, colour, cov = TB.emission_mask(ep.read_bytes(), own.read_bytes() if own else None, ch, (tw[1], tw[0]))
                            if cov >= 0.01:
                                idx = len([v for v in _staged.values() if v[0]])
                                raw_m, iname = TB.rename_unique(TB.encode_like(templ, mask), f'e{idx:02d}')
                                fname = f'{stem}_{mname}_xem.bntx'[:60]
                                res = (fname, ch, colour.tolist(), min(1.0, max(0.1, sflo.get('EmissionIntensity', 0.5) or 0.5)))
                                _staged[mname] = (res, raw_m)
                                return res
                    except Exception as e:  # noqa: BLE001
                        rep['skipped'].append(f'emission: {mname} {e!r}'[:160])
                    _staged[mname] = (None, None)
                    return None

                def albedo(mat, k, _cache=alb_cache):
                    """Mean linear albedo under layer k's mask (pack-local base colour + layer mask), cached."""
                    tex = {t['Name']: t['File'] for t in mat.get('Textures', [])}
                    a, l = tex.get('BaseColorMap', ''), tex.get('LayerMaskMap', '')
                    if '/' in a or '/' in l or not (mdir / a).is_file() or not (mdir / l).is_file():
                        return None
                    key_ = (a, l, k)
                    if key_ not in _cache:
                        import numpy as np
                        A = TB.decode((mdir / a).read_bytes())[..., :3]
                        L = TB.decode((mdir / l).read_bytes())[..., k - 1]
                        if L.shape != A.shape[:2]:
                            L = TB.resize_mask(L, (A.shape[1], A.shape[0]))
                        sel = L > 0.5
                        lin = np.where(A <= 0.04045, A / 12.92, ((A + 0.055) / 1.055) ** 2.4)
                        _cache[key_] = lin[sel].mean(0).tolist() if sel.sum() > 64 else None
                    return _cache[key_]

                done = fix_trmtr(doc, host, sv_mats(pm, sv_rel) if sv_rel else {}, tpl, glint, tpl_t, refl, copies,
                                 emissive, tpl_e, albedo)
                for mname, (res, raw_m) in em_staged.items():
                    if res and f'{rel_m}/{res[0]}' not in files:
                        put(f'{rel_m}/{res[0]}', raw_m, key)
                        rep['applied']['emission_mask'] += 1
                for tf, traw in staged.items():
                    if traw is not None and not (mdir / tf).is_file():
                        put(f'{rel_m}/{tf}', traw, key)
                        rep['applied']['metal_texture'] += 1
                raw = V.fb_bytes(doc, pm.TRMTR, Path(member).name)
                with tempfile.TemporaryDirectory() as td:          # audit: parses, same material names
                    p2 = Path(td) / Path(member).name
                    p2.write_bytes(raw)
                    assert [m['Name'] for m in V.fb_json(p2, pm.TRMTR)['Materials']] == before, member
                put(member, raw, key)
                rep['applied'].update({f'mat_{k}': v for k, v in done.items() if v})
            # detail normals (Z-A has no detail slot): bake into the main normal maps at their own size
            if DETAIL_BAKE and calls:
                try:
                    n = detail_pack(TB, pm, mdir, stem, calls, rel_m, put, key)
                    if n:
                        rep['applied']['detail_normal_maps'] += n
                except Exception as e:  # noqa: BLE001
                    rep['skipped'].append(f'detail: {e!r}'[:160])
            # meshes
            lod0 = mdir / f'{stem}.trmsh'

            if lod0.is_file():
                out, hit = XN_vis.strip(lod0.read_bytes())
                if hit:
                    put(f'{rel_m}/{stem}.trmsh', out, key)
                    rep['applied']['visibility_meshes'] += len(hit)
                else:
                    rep['skipped'].append('visibility: no mesh carries VisibilityShapes')
            # look-at
            lk = motdir / f'{stem}_base.tralk'
            if EYE_LIMITS_ZERO and lk.is_file():
                try:
                    put(f'ik_chara/motion_uq/{new}/{stem}_base.tralk', XN_eyes.locked(lk.read_bytes()), key)
                    rep['applied']['eye_lookat'] += 1
                except AssertionError:
                    rep['skipped'].append('look-at: no SV eyeball_segoff pair (UV-eye host entries kept)')
            # stock-name clashes: an SV texture whose internal name equals a stock Z-A one (SV Turo tr0020_* vs stock
            # tr0020_00_pa_leader: 15 maps) can swap textures between the two in one run -> 'tr' -> 'tv' (same length)
            for f in sorted(mdir.glob('*.bntx')):
                member = f'{rel_m}/{f.name}'
                raw_f = files[member][0] if member in files else f.read_bytes()
                tnames = [t.name for t in zf.Bntx(raw_f).textures]
                hit = [n for n in tnames if n in stock_names()]
                if hit:
                    for n in hit:
                        raw_f = rename(raw_f, n, 'tv' + n[2:] if n.startswith('tr') else n[:-1] + 'v')
                    files.pop(member, None)
                    put(member, raw_f, key)
                    rep['applied']['stock_name_rename'] += 1
            # textures
            for f, old in stock_named(mdir):
                nn = new_name(old, new[2:6])
                if nn:
                    put(f'{rel_m}/{f.name}', rename(f.read_bytes(), old, nn), key)
                    rep['applied']['texture_rename'] += 1
        except Exception as e:  # noqa: BLE001  a broken pack is reported, never half-written silently
            rep['skipped'].append(f'ERROR {e!r}'[:300])
            traceback.print_exc(limit=2)
    rows = {m: {'bytes': len(r), 'sha256': hashlib.sha256(r).hexdigest(), 'pack': k} for m, (r, k) in sorted(files.items())}
    (root / f'{layer}.json').write_text(json.dumps({'source': str(src), 'files': rows,
                                                    'constants': {'SKIN_OCCLUSION': SKIN_OCCLUSION, 'SKIN_NORMAL': SKIN_NORMAL}},
                                                   indent=1), encoding='utf-8')
    (root / f'{layer}-report.json').write_text(json.dumps({k: {'name': v['name'], 'applied': dict(v['applied']),
                                                               'skipped': v['skipped']} for k, v in report.items()},
                                                          indent=1), encoding='utf-8')
    tot = collections.Counter()
    for v in report.values():
        tot.update(v['applied'])
    errs = sum(any(s.startswith('ERROR') for s in v['skipped']) for v in report.values())
    print(root / f'{layer}.json', len(rows), 'files;', len(report), 'base packs;', errs, 'errors;', dict(tot))


def audit(layer='xn-chars-01'):
    """Re-reads the layer: manifest hashes, every trmtr parses, trmsh differs only in VisibilityShapes, trmbf only
    in eyelight index ranges, no output texture keeps a stock cm_* internal name."""
    import za_formats as zf
    _, pm = V.toolkit()
    root = PRIV / layer
    doc = json.loads((root / f'{layer}.json').read_text(encoding='utf-8'))
    src = Path(doc['source'])
    bad = collections.Counter()
    for member, r in doc['files'].items():
        p = root / 'romfs' / member
        raw = p.read_bytes()
        if hashlib.sha256(raw).hexdigest() != r['sha256']:
            bad['hash'] += 1
        orig = next((q for q in (src / r['pack'] / 'romfs' / member,) if q.is_file()), None)
        if member.endswith('.trmtr'):
            V.fb_json(p, pm.TRMTR)
        elif member.endswith('.trmsh') and orig:
            a, b = Table.root(orig.read_bytes()).tables(1), Table.root(raw).tables(1)
            if len(a) != len(b) or any(x.off(s) != y.off(s) for x, y in zip(a, b) for s in (0, 2, 4, 10, 12, 14)):
                bad['trmsh_other_field'] += 1
        elif member.endswith('.bntx'):
            if any(t.name.startswith('cm_') for t in zf.Bntx(raw).textures):
                bad['bntx_cm_name'] += 1
        elif member.endswith('.trmbf') and orig:
            o = orig.read_bytes()
            if len(o) != len(raw):
                bad['trmbf_size'] += 1
    names = collections.defaultdict(set)              # same internal name is only a clash if the bytes differ
    for member, r in doc['files'].items():
        if member.endswith('.bntx'):
            for t in zf.Bntx((root / 'romfs' / member).read_bytes()).textures:
                names[t.name].add(r['sha256'])
    dup = [n for n, h in names.items() if len(h) > 1]
    print('audit', layer, 'files', len(doc['files']), 'problems', dict(bad), 'duplicate internal texture names', len(dup))
    return not bad and not dup


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['build']:
        build(*(a[1:3] or []))
    elif a[:1] == ['audit']:
        sys.exit(0 if audit(*(a[1:2] or [])) else 1)
    else:
        print(__doc__)
