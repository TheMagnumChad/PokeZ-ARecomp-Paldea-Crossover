"""VY: vy72-ambient-fx-poco-02 = vy72 (VY_ambient_fx) + stock fountain sound. Stock Z-A attaches fountain sound as a
pe_AudioGeneratorComponent SIBLING of the ManagedParticle under the fountain placement (Lumiose t1_clod01_1: t1_ar007/
ar008/... ObjectTemplates, 22 of them; payload 220 bytes, events PLAY_/STOP_IK_ENV_POS_FOUNTAIN_FLORGES_LP, no paths).
Here: that stock payload cloned byte-for-byte as a second child of vy72's fountain SceneObject (SV's own audio generator
stays stripped: its SV event names have no Z-A bank). Open (inference): whether the Lumiose env bank is resident in
p1_wrld; if not, the generator is silent but harmless. Replaces vy72 in a stack (same files + this child).
Usage: VY_ambient_fx_audio.py --build OUT   (stock payload from D:/Games/Paldea/temp/vy/stock-fountain-audio.pkl)
"""
import hashlib, json, pickle, sys
from pathlib import Path

import W4_scene_write as W
import VY_ambient_fx as A
import VY_stream_variants as SV
import W4V_layers as L

PKL = Path('D:/Games/Paldea/temp/vy/stock-fountain-audio.pkl')


def build():
    _, audio = pickle.loads(PKL.read_bytes())
    real = W.write

    def write(s):                                     # hook the part write: add the audio child to the fountain object
        for o in s['objects']:
            if o.get('id') == W.object_id('vy72', 'fountain') and len(o['children']) == 1:
                o['children'].append(dict(audio, children=[], id=W.object_id('vy72', 'audio')))
        return real(s)
    W.write = write
    try:
        f, rep = A.build()
    finally:
        W.write = real
    logical = L.part_names('p1_wrld', 'p1_vwrfx01')[0]
    kids = [c['type'] for c in W.parse(f[logical])['objects'][0]['children']]
    assert kids == ['ManagedParticle', 'pe_AudioGeneratorComponent'], kids
    return f, dict(rep, audio='stock FOUNTAIN_FLORGES_LP generator', children=kids)


if __name__ == '__main__':
    f, rep = build(); print(rep, len(f), 'files')
    if len(sys.argv) > 2 and sys.argv[1] == '--build':
        root = Path(sys.argv[2]); assert not root.exists(); rows = {}
        for rel, body in f.items():
            d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
            rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
        (root / f'{root.name}.json').write_text(json.dumps({'src': 'VY_ambient_fx_audio.py', 'report': rep, 'files': rows}, indent=1))
        print(root)
