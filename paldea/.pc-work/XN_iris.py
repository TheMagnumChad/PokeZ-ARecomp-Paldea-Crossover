"""XN: iris colour. SV's eye (Standard, EnableLerpBaseColorEmission) lights the iris with emission layers
(Nemona: EmissionIntensity 0.65; layer 2 orange x0.6, layer 3 gold ring x2); W24 maps the eye onto the Z-A body
template, whose emission switch is off, so only the dark base layers remain (vhn-67u: dark red-brown iris, flat
yellow blob). Fold the emission into the eye's layer colours: lit_k = min(1, base_k + E_k * I_k * I), shadow = lit
(the eye stays unshaded, xn-face-01 rule).
# shortcut: additive approximation of SV's emission; SV's exact lerp/bloom is not reproduced.
    XN_iris.py build <overlay with trmtr files> <new name>   -> private/<new name>"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_convert as V  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SV = V.sv_path('chara/model_uq/tr0040_friend/tr0040_00.trmtr')


def sv_emission(pm):
    eye = next(m for m in V.fb_json(SV, pm.TRMTR)['Materials'] if m['Name'] == 'eye')
    vec = {v['Name']: [float(v['Value'].get(c, 0)) for c in 'XYZ'] for v in eye.get('Vec4fParams', []) if 'Value' in v}
    fl = {f['Name']: float(f.get('Value', 0.0)) for f in eye.get('FloatParams', [])}
    g = fl.get('EmissionIntensity', 0.0)
    return {k: [c * fl.get(f'EmissionIntensityLayer{k}', 0.0) * g for c in vec.get(f'EmissionColorLayer{k}', [0, 0, 0])]
            for k in range(1, 5)}


def fold(doc, add):
    done = []
    for m in doc['Materials']:
        if m['Name'] != 'eye':
            continue
        vec = {v['Name']: v for v in m.get('Vec4fParams', [])}
        for k, e in add.items():
            if not any(e) or f'BaseColorLayer{k}' not in vec:
                continue
            lit = vec[f'BaseColorLayer{k}']['Value']
            new = {c: min(1.0, float(lit.get(c, 0)) + x) for c, x in zip('XYZ', e)}
            lit.update(new)
            if f'ShadowingColorLayer{k}' in vec:
                vec[f'ShadowingColorLayer{k}']['Value'].update(new)
            done.append(f'L{k} -> {[round(new[c], 3) for c in "XYZ"]}')
    return done


if __name__ == '__main__':
    assert sys.argv[1:2] == ['build'] and len(sys.argv) == 4, __doc__
    src, name = Path(sys.argv[2]), sys.argv[3]
    root = PRIV / name
    assert not root.exists(), root
    _, pm = V.toolkit()
    add = sv_emission(pm)
    rows, report = {}, []
    for p in sorted((src / 'romfs').rglob('*.trmtr')):
        member = p.relative_to(src / 'romfs').as_posix()
        doc = V.fb_json(p, pm.TRMTR)
        rep = fold(doc, add)
        assert rep, f'no eye layer changed in {p.name}'
        report += [f'{p.name} eye {r}' for r in rep]
        raw = V.fb_bytes(doc, pm.TRMTR, p.name)
        dst = root / 'romfs' / member
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        rows[member] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    (root / f'{name}.json').write_text(json.dumps({'source': str(src), 'files': rows, 'report': report}, indent=1),
                                      encoding='utf-8')
    print(root / f'{name}.json'); print('\n'.join(report))
