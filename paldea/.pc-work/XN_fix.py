"""XN: W24 material shadow colours. W24_convert.convert_materials copies BaseColor/BaseColorLayerN from SV but leaves
the Z-A host template's ShadowingColor/ShadowingColorLayerN, so (Nemona, rel-03):
  skin   lit (0.658,0.402,0.25) vs host shadow (0.692,0.393,0.237): no visible shading, flat orange face/arms;
  palm   upperbody_skin layer 3 (lym B = palm/finger insides) has the host's unused-layer placeholder (0,1,1): teal palm;
  eye    host body ShadowingColor (0.28,0.19,0.35): lavender eye whites (SV's eye is emission-lit, no terminator);
  lashes host eyebrow ShadowingColor (0.51,0.22,0.18) on BaseColor 0.01: lashes/brows read thin red-brown, not black.
Rule: shadow = lit x the template's own shadow/lit ratio (skin: host layer 1; other: host base), eye shadow = lit,
eyebrow/eyelash shadow = 0.6 x lit, cyan placeholders on any active layer replaced.
    XN_fix.py build [out-name]   -> private/<out-name> overlay (default xn-face-01) + <out-name>.json (VH_EXTRA form)
    XN_fix.py check [out-name]   -> rebuilds in memory, compares with the overlay, asserts the rules
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_convert as V  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
PACK = PRIV / 'w24/chars3g-rel-03/tr0040_friend-tr0040_00/romfs'
MDIR = 'ik_chara/model_uq/tr4003_00_friendxx'
HOST = V.za_path('ik_chara/model_uq/tr0007_00_friend_f/tr0007_00.trmtr')
FILES = ('tr4003_00.trmtr', 'tr4003_00_00.trmtr')
CYAN = (0.0, 1.0, 1.0)


def _v(d):
    return [float(d.get(c, 0.0)) for c in 'XYZ']


def _mul(a, b, w):
    return {'X': a[0] * b[0], 'Y': a[1] * b[1], 'Z': a[2] * b[2], 'W': w}


def _ratio(sh, lit):
    return [s / l if l > 1e-4 else 1.0 for s, l in zip(sh, lit)]


def role_of(name):
    return V.ROLE.get(name) or ('body_skin' if name.endswith('_skin') else 'body')


def fix_material(m, tpl, name):
    """In place on a converted IkCharacter material m (template tpl = host material of its role). Returns changes."""
    if name == 'eye_lens':                     # collapsed in Z-A (W24 degenerate): never drawn
        return []
    vec = {v['Name']: v for v in m.get('Vec4fParams', [])}
    tv = {v['Name']: _v(v['Value']) for v in tpl.get('Vec4fParams', []) if 'Value' in v}
    lit = lambda k: _v(vec[k]['Value']) if k in vec and 'Value' in vec[k] else [1.0, 1.0, 1.0]  # noqa: E731
    role = role_of(name)
    base_r = _ratio(tv.get('ShadowingColor', [1, 1, 1]), tv.get('BaseColor', [1, 1, 1]))
    if name == 'eye':
        r_layer = r_base = [1.0, 1.0, 1.0]
    elif role == 'eyebrow':
        r_layer = r_base = [0.6, 0.6, 0.6]
    elif role in ('face_skin', 'body_skin'):
        r_layer = _ratio(tv.get('ShadowingColorLayer1', [1, 1, 1]), tv.get('BaseColorLayer1', [1, 1, 1]))
        r_base = base_r
    else:
        r_layer, r_base = base_r, None          # clothes: keep Z-A's own shadow tints, replace placeholders only
    done = []
    for k in range(1, 5):
        key = f'ShadowingColorLayer{k}'
        if key not in vec:
            continue
        cur, lk = _v(vec[key]['Value']), lit(f'BaseColorLayer{k}')
        placeholder = all(abs(a - b) < 1e-3 for a, b in zip(cur, CYAN))
        lighter = any(s > l * 1.05 + 1e-3 for s, l in zip(cur, lk))   # host shade tuned for a darker/other colour
        if r_base is None and not (placeholder or lighter):
            continue
        vec[key]['Value'] = _mul(lit(f'BaseColorLayer{k}'), r_layer, 0.0)
        done.append(key)
    if r_base is not None and 'ShadowingColor' in vec:
        vec['ShadowingColor']['Value'] = _mul(lit('BaseColor'), r_base, 0.0)
        done.append('ShadowingColor')
    return done


def build_bytes():
    _, pm = V.toolkit()
    host = {m['Name']: m for m in V.fb_json(HOST, pm.TRMTR)['Materials']}
    out, report = {}, []
    for f in FILES:
        doc = V.fb_json(PACK / MDIR / f, pm.TRMTR)
        for m in doc['Materials']:
            ch = fix_material(m, host[role_of(m['Name'])], m['Name'])
            report.append(f"{f} {m['Name']}: {' '.join(ch) or '-'}")
        out[f'{MDIR}/{f}'] = V.fb_bytes(doc, pm.TRMTR, f)
    return out, report


def selfcheck(blobs):
    _, pm = V.toolkit()
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / 'x.trmtr'
        p.write_bytes(blobs[f'{MDIR}/tr4003_00_00.trmtr'])
        mats = {m['Name']: {v['Name']: _v(v['Value']) for v in m['Vec4fParams'] if 'Value' in v}
                for m in V.fb_json(p, pm.TRMTR)['Materials']}
    for n, v in mats.items():
        for k in range(1, 5):
            assert v.get(f'ShadowingColorLayer{k}', [0, 0, 0]) != list(CYAN), (n, k)
    us = mats['upperbody_skin']
    assert us['ShadowingColorLayer1'][0] < us['BaseColorLayer1'][0] * 0.8, 'skin terminator still flat'
    assert mats['eye']['ShadowingColor'] == mats['eye']['BaseColor'], 'eye white still shaded'
    assert max(mats['eyelash']['ShadowingColor']) < 0.05, 'lash shadow not dark'


def main(argv):
    cmd = argv[0] if argv else 'check'
    name = argv[1] if len(argv) > 1 else 'xn-face-01'
    root = PRIV / name
    blobs, report = build_bytes()
    selfcheck(blobs)
    if cmd == 'build':
        assert not root.exists(), f'{root} exists: pick a new name'
        rows = {}
        for member, raw in blobs.items():
            p = root / 'romfs' / member
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(raw)
            rows[member] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
                            'src_sha256': hashlib.sha256((PACK / member).read_bytes()).hexdigest()}
        (root / f'{name}.json').write_text(json.dumps({'source': str(PACK / MDIR), 'files': rows,
                                                       'report': report}, indent=1), encoding='utf-8')
        print(root / f'{name}.json')
    else:
        doc = json.loads((root / f'{name}.json').read_text(encoding='utf-8'))
        for member, raw in blobs.items():
            assert hashlib.sha256(raw).hexdigest() == doc['files'][member]['sha256'], member
        print('check ok', len(blobs), 'files')
    print('\n'.join(r for r in report if not r.endswith(': -'))[:1500])


if __name__ == '__main__':
    main(sys.argv[1:])
