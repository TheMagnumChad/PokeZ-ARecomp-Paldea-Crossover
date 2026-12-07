"""XN: skin form. Stock Z-A faces paint their form into the textures (Lida face, over the face triangles: albedo
lightness std 0.168, normal-map tilt mean 0.109 / p95 0.53, AO mean 0.61); SV relies on its SSS shader instead, so
Nemona's maps are soft (0.066, 0.066 / 0.23, AO 0.92) and Z-A's toon shading has little to work with. Scale the skin
materials' OcclusionStrength and NormalHeight towards the stock spread.
# shortcut: uniform parameter scale (AO 0.92 -> ~0.65 if the shader lerps by strength; normal tilt x1.7); upgrade
# to authored AO/normal maps if the run shows blotches.
    XN_skinform.py build <trmtr overlay dir> <new name>"""
import hashlib, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_convert as V  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SKIN = ('face_skin', 'upperbody_skin')
SET = {'OcclusionStrength': 3.6, 'NormalHeight': 1.7}

if __name__ == '__main__':
    assert sys.argv[1:2] == ['build'] and len(sys.argv) == 4, __doc__
    src, name = Path(sys.argv[2]), sys.argv[3]
    root = PRIV / name
    assert not root.exists(), root
    _, pm = V.toolkit()
    rows, rep = {}, []
    for p in sorted((src / 'romfs').rglob('*.trmtr')):
        member = p.relative_to(src / 'romfs').as_posix()
        doc = V.fb_json(p, pm.TRMTR)
        for m in doc['Materials']:
            if m['Name'] in SKIN:
                for f in m['FloatParams']:
                    if f['Name'] in SET:
                        rep.append(f"{p.name} {m['Name']}.{f['Name']} {f.get('Value')} -> {SET[f['Name']]}")
                        f['Value'] = SET[f['Name']]
        raw = V.fb_bytes(doc, pm.TRMTR, p.name)
        dst = root / 'romfs' / member
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        rows[member] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    assert len(rep) == 8, rep
    (root / f'{name}.json').write_text(json.dumps({'source': str(src), 'files': rows, 'report': rep}, indent=1), encoding='utf-8')
    print(root / f'{name}.json'); print('\n'.join(rep[:4]))
