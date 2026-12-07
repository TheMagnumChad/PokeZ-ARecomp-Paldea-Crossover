"""PM: W24 REV 04 SV models for the oz-ap2-tf22 stage (Arven, Penny at the Academy courtyard, W6C Nemona).
Same keys and machinery as OZ_overlay (imported and patched in memory, never edited); new sv stage name
oz-ap2-tf22-ozsv and its own variants file (OZ's oz-variants.json is not touched).

    python -B PM_overlay.py build | check
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
_cli = sys.argv[1:]

import OZ_overlay as Z  # noqa: E402  (tf22 argv/env, W24 REV 04 pack set)
import PM_stage as P  # noqa: E402

O, OO = Z.O, Z.OO
SV_STAGE = 'oz-ap2-tf22-ozsv'
KEYS = {Z.ARVEN_NPC: Z.ARVEN, Z.PENNY_NPC: Z.PENNY, 'npc_pld_w6_nemona': Z.NEMONA}


def patch():
    cur = {'keys': KEYS}

    def _map(stage_dir, edition='violet'):
        return {npc: key.split('-')[0] for npc, key in cur['keys'].items()}
    O.map_dk = O.map_w25 = _map
    O.alias_row = OO.alias_row
    out = Z.PRIVATE / 'w24' / 'pm-variants.json'
    out.write_text(json.dumps(KEYS, indent=1) + '\n', encoding='utf-8')
    O.VARIANTS = out


def build():
    patch()
    if (O.OUT / SV_STAGE / 'sv-manifest.json').is_file():
        return {'stage': SV_STAGE, 'skipped': 'exists'}
    m = O.build('dk', P.OUT, name=SV_STAGE, rev='v3')
    got = {n: m['npcs'].get(n) for n in KEYS}
    if got != KEYS:
        raise ValueError(f'not every NPC converted: {got}')
    return {'stage': SV_STAGE, 'npcs': len(m['npcs']), 'templates': m['templates']}


if __name__ == '__main__':
    cmd = (_cli or ['build'])[0]
    if cmd == 'build':
        print(json.dumps(build()))
    elif cmd == 'check':
        patch()
        print(SV_STAGE, json.dumps(O.check(SV_STAGE))[:300])
