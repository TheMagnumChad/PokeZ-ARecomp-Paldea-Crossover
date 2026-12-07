"""VY round 13: softer sand/grass/rock edges on the 32 court-area ground sub-meshes (m290-29f, m330-33f).
Only the GroundVertexBlend3MT FloatParams of every row change; meshes, textures, names stay.
Values are stock Lumiose ones (no stock beach exists): soft = Contrast1 0.765 (t1_cliff01water_riverbed_vtx)
+ Influence1 0.319 (t1_g_ground04_cliff01_01_); softer = Contrast1 0.765 + Influence1 0.1 (stock water edges).
Usage: VY_blend_soft.py OUT_DIR | --check
"""
import hashlib
import json
import sys
from pathlib import Path

import W4_ground_blend as G
from VY_ground_parts import DIRS
from VY_surface_first import SRC

REL = 'field_graphic/p1/{d}/a_sch_studio01.trmtr'
LEVELS = {'soft': {'Contrast1': 0.765, 'Influence1': 0.319}, 'softer': {'Contrast1': 0.765, 'Influence1': 0.1}}
P = 'D:/Games/Paldea/pc-agent-20261114/private/'


def soften(raw, values):
    t = G.fb_read(raw, 'trmtr')
    n = 0
    for m in t['Materials']:
        assert m['Shader'][0]['Name'] == 'GroundVertexBlend3MT'
        for p in m['FloatParams']:
            if p['Name'] in values:
                p['Value'] = values[p['Name']]; n += 1
    assert n == 2 * len(t['Materials'])
    body = G.fb_write(t, 'trmtr')
    back = G.fb_read(body, 'trmtr')
    assert all({p['Name']: round(p.get('Value', 0), 3) for p in m['FloatParams']}['Influence1'] == round(values['Influence1'], 3)
               for m in back['Materials'])
    return body


if __name__ == '__main__':
    if sys.argv[1:] in ([], ['--check']):
        soften((Path(SRC) / REL.format(d='m338')).read_bytes(), LEVELS['soft'])
        print('VY13 blend self-check passed')
        sys.exit()
    out = Path(sys.argv[1])
    for name, values in LEVELS.items():
        rep = {}
        for d in DIRS:
            rel = REL.format(d=d); raw = (Path(SRC) / rel).read_bytes(); body = soften(raw, values)
            dst = out / name / 'romfs' / rel; dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(body)
            rep[rel] = {'src_sha256': hashlib.sha256(raw).hexdigest(), 'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
        (out / f'vy13-blend-{name}.json').write_text(json.dumps({'VH_EXTRA': [str(out / name / 'romfs')], 'values': values,
            'note': 'add after vy7 layers; no overlap with scene overlays', 'files': rep}, indent=1))
    print('built', list(LEVELS))
