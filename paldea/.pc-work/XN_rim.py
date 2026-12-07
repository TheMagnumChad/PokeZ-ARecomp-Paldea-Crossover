"""XN: rim light. W24 gives every SV material the shared white RimLightMaskMap, so the template's rim light
(RimLightIntensity 0.4 on skin) covers the whole surface; stock Z-A rim masks are mostly dark (Lida face_02_msk mean
0.19, body_02_msk 0.22), limiting rim to edges. Without a per-character mask, scale RimLightIntensity and
BackRimLightIntensity by the stock mask mean wherever the mask is the white one.
# shortcut: uniform scale instead of an authored edge mask; author one from SV AO/curvature if this reads too dull.
    XN_rim.py build <overlay with trmtr files> <new name>   -> private/<new name> (same members, rim scaled)"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_convert as V  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SCALE = 0.2                       # stock rim-mask mean (face 0.19, body 0.22)
KEYS = ('RimLightIntensity', 'BackRimLightIntensity')


def scale_rim(doc):
    done = []
    for m in doc['Materials']:
        if m['Shader'][0]['Name'] != 'IkCharacter':
            continue
        rim = next((t['File'] for t in m.get('Textures', []) if t['Name'] == 'RimLightMaskMap'), '')
        if 'white_msk' not in rim:
            continue
        for f in m.get('FloatParams', []):
            if f['Name'] in KEYS and f.get('Value'):
                f['Value'] = round(float(f['Value']) * SCALE, 6)
                done.append(f"{m['Name']}.{f['Name']}")
    return done


if __name__ == '__main__':
    assert sys.argv[1:2] == ['build'] and len(sys.argv) == 4, __doc__
    src, name = Path(sys.argv[2]), sys.argv[3]
    root = PRIV / name
    assert not root.exists(), root
    _, pm = V.toolkit()
    rows, report = {}, []
    for p in sorted((src / 'romfs').rglob('*.trmtr')):
        member = p.relative_to(src / 'romfs').as_posix()
        doc = V.fb_json(p, pm.TRMTR)
        report += [f'{p.name} {d}' for d in scale_rim(doc)]
        raw = V.fb_bytes(doc, pm.TRMTR, p.name)
        dst = root / 'romfs' / member
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        back = V.fb_json(dst, pm.TRMTR)                     # readback: only the rim floats changed
        a = {(m['Name'], f['Name']): f.get('Value') for m in doc['Materials'] for f in m.get('FloatParams', [])}
        b = {(m['Name'], f['Name']): f.get('Value') for m in back['Materials'] for f in m.get('FloatParams', [])}
        assert all(abs((a[k] or 0) - (b[k] or 0)) < 1e-5 for k in a), p.name
        rows[member] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    (root / f'{name}.json').write_text(json.dumps({'source': str(src), 'files': rows, 'report': report}, indent=1),
                                      encoding='utf-8')
    print(root / f'{name}.json', len(report), 'rim values scaled')
