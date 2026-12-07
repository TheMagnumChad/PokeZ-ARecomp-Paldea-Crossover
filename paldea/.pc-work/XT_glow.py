"""XT round 2 (W11): xt-glow-01, Violet's own 24h graph + clip for the Cabo Poco cliff-top house (objects_un_t01house02).

Violet 4.0 ships objects_un_t01house02.{tracn,tracr,tracm,tracp,tracl,tracs}; the shared-build store never staged them
(vhn-82t read 0 of 6, house01 read 6 of 6), so the stained glass sat at its material EmissionIntensity 4.0 all day.
Violet's clip (241 frames = 24 h): stainedglass01 4.0 -> 0 at 08:00, 0 until 18:00, ramps 0.8/1.6/2.4/3.2 to 4.0
by 19:00; door01 the same at 2.0. Files are copied byte for byte from the player's Violet (same format as Z-A per
CLAUDE-2-HANDOFF "Format check"). Supersedes vy31-glass: do not stack (vy31 caps the night glow at 0.5).
Other emissive Poco models without a Violet 24h clip (cave moss, pot_olive02, t01house02_light01) are static in SV too.
Also objects_un_pokemoncenter01 (store had only its .tracn): Violet graph + _24h.tracm.
Usage: XT_glow.py build | --check
"""
import hashlib, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W4_ground_blend as G
from W9_archive import Game

OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/xt-glow-01')
BASE = 'field_graphic/terrain_model/objects_un_t01house02/objects_un_t01house02'
EXTS = ('.tracn', '.tracr', '.tracm', '.tracp', '.tracl', '.tracs')


PC = 'field_graphic/terrain_model/objects_un_pokemoncenter01/objects_un_pokemoncenter01'


def files():
    # Pokemon Center: the store staged only .tracn; Violet's _24h.tracm keys the signs/glass/advertising.
    want = [BASE + e for e in EXTS] + [PC + e for e in EXTS if e != '.tracm'] + [PC + '_24h.tracm']
    with Game('violet') as g:
        f = {p: g.read(p) for p in want}
    assert all(f.values()), 'Violet graph incomplete'
    t = G.fb_read(f[BASE + '.tracm'], 'tracm')
    glass = [iv for tr in t['Tracks'] for mt in tr.get('MaterialAnimation', {}).get('MaterialTrack', [])
             if mt['Name'] == 'objects_un_t01house02_stainedglass01' for iv in mt['InitValues']]
    assert glass and glass[0]['List']['Values'][0]['Value'] == 4.0 and t['Info']['FrameCount'] == 241
    return f


if __name__ == '__main__':
    f = files()
    if sys.argv[1:] == ['--check']:
        print('XT glow check passed', {k.split('/')[-1]: len(v) for k, v in f.items()}); sys.exit()
    if sys.argv[1:] != ['build']:
        raise SystemExit(__doc__)
    assert not OUT.exists(), f'{OUT} exists'
    rows = {}
    for rel, raw in f.items():
        p = OUT / 'romfs' / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw)
        rows[rel] = {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
    (OUT / 'xt-glow-01.json').write_text(json.dumps({'src': 'XT_glow.py', 'files': rows,
        'note': 'Violet house02 24h graph; supersedes vy31-glass (never stack)'}, indent=1))
    print(OUT / 'xt-glow-01.json', len(rows))
