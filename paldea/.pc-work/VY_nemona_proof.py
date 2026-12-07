"""VY: single-change proofs for the Nemona "planes" fault (her skinned mesh exploding at the Cabo Poco court).
  lookat-off : her rel-03 .tralk with the turn limits (fields 8-11) of ALL entries (head 'look' + both eyeballs)
               set to 0 -> no look-at motion. Superset of XN's xn-face-02 (eyes only), same structure, no entry removed.
  pg-02      : the two files that differ between chars3g-pg-02 and the mounted chars3g-rel-03 (look-at .tralk and
               the RZ-baked idle01 .tranm), i.e. her pack from before the gaze cap / face bake.
Writes private/vy16-<name>/romfs + vy16-<name>.json (VH_EXTRA form, like xn-face-02.json).
Usage: VY_nemona_proof.py build | --check
"""
import hashlib
import json
import sys
from pathlib import Path

import W24_secondary as S

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
DIR = 'ik_chara/motion_uq/tr4003_00_friendxx/'
LK = DIR + 'tr4003_00_base.tralk'
IDLE = DIR + 'tr4003_00_00015_def02_idle01.tranm'
REL = PRIV / 'w24/chars3g-rel-03/tr0040_friend-tr0040_00/romfs'
PG = PRIV / 'w24/chars3g-pg-02/tr0040_friend-tr0040_00/romfs'


def lookat_off(raw):
    doc = S.decode(raw, 'lk_root')
    for e in doc[4]:
        for f in (8, 9, 10, 11):
            e[f] = 0.0
    out = S.encode(doc, 'lk_root')
    back = S.decode(out, 'lk_root')
    assert len(back[4]) == len(doc[4]) == 3 and all(e[f] == 0.0 for e in back[4] for f in (8, 9, 10, 11))
    return out


def variants():
    assert (REL / LK).read_bytes() != (PG / LK).read_bytes() and (REL / IDLE).read_bytes() != (PG / IDLE).read_bytes()
    return {'lookat-off': {LK: lookat_off((REL / LK).read_bytes())},
            'pg-02': {LK: (PG / LK).read_bytes(), IDLE: (PG / IDLE).read_bytes()}}


if __name__ == '__main__':
    v = variants()
    if sys.argv[1:] != ['build']:
        print('VY16 self-check passed:', {k: list(f) for k, f in v.items()}); sys.exit()
    for name, files in v.items():
        root = PRIV / f'vy16-{name}'
        assert not root.exists(), root
        rows = {}
        for rel, body in files.items():
            d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
            rows[rel] = {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
        (root / f'vy16-{name}.json').write_text(json.dumps({'source': str(REL if name == 'lookat-off' else PG),
                                                            'files': rows}, indent=1), encoding='utf-8')
        print(root / f'vy16-{name}.json')
