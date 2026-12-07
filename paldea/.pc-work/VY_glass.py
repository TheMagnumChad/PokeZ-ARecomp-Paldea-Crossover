"""VY: daylight stained glass (vy31-glass). The cliff-top house (objects_un_t01house02, Cabo Poco) has an emissive
stained-glass window: material objects_un_t01house02_stainedglass01 (Standard, EmissionColorMap _emv, EmissionIntensity
4.0). Nothing in the row ties it to time of day (no night/light int param; inference: SV scales object emission by its
own time-of-day environment, which the Z-A env we run does not do for this row), so it glows at noon.
Fix: EmissionIntensity 4.0 -> 0.5 (still a faint glow at night). One float, one file.
Usage: VY_glass.py OUT_DIR | --check
"""
import hashlib, json, sys
from pathlib import Path

import W4_ground_blend as G

SRC = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')
REL = 'field_graphic/terrain_model/objects_un_t01house02/objects_un_t01house02.trmtr'
MAT, NEW = 'objects_un_t01house02_stainedglass01', 0.5


def body():
    raw = (SRC / REL).read_bytes()
    # (fb_write re-serialises: bytes differ from SV's file, content checked below)
    t = G.fb_read(raw, 'trmtr')
    m, = [m for m in t['Materials'] if m['Name'] == MAT]
    p, = [p for p in m['FloatParams'] if p['Name'] == 'EmissionIntensity']
    assert p['Value'] == 4.0
    p['Value'] = NEW
    out = G.fb_write(t, 'trmtr')
    assert G.fb_read(out, 'trmtr') == t
    return out


if __name__ == '__main__':
    b = body()
    if sys.argv[1:] in ([], ['--check']):
        print('VY31 self-check passed', len(b)); sys.exit()
    root = Path(sys.argv[1]); assert not root.exists()
    d = root / 'romfs' / REL; d.parent.mkdir(parents=True); d.write_bytes(b)
    (root / 'vy31-glass.json').write_text(json.dumps({'src': 'VY_glass.py', 'files': {REL: {
        'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}}}, indent=1))
    print(root / 'vy31-glass.json')
