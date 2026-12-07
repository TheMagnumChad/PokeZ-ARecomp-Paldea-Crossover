"""OZ: W24 REV 04 SV models for Arven, Penny and every Nemona battle NPC, each keeping its tf22 trainer name key.
New stage names only; W24_sv_overlay.py and OO_overlay.py are imported and patched in memory, never edited.

Stages (private/w24/sv-stages/<name>):
  oz-ap-tf22-ozsv        on private/chatgpt/OZ/oz-ap-tf22 (OZ_stage.py): Arven (tr0070_senior-tr0070_00), Penny
                         (tr0050_junior-tr0050_00) and W6C's Nemona npc_pld_w6_nemona (tr0040_friend-tr0040_00, tf22 name
                         added by OZ_stage)
  ek5-tf22-ozsv          on private/ek5-tf22: the EK5 opening Nemona npc_pld_ek_estate_nemona
  pg2-tf22-qaopen-ozsv   on private/chatgpt/ET/r1-tf22/pg2/stock-qa-open: the eight PG badge-battle Nemonas

OO_overlay.alias_row is reused: a tf22 name-key source row (pld_tr_*) gets its own alias asset per NPC, so each Nemona,
Arven and Penny keep their own personal name instead of inheriting another NPC's.

    python -B OZ_overlay.py build | check | table
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
_cli = sys.argv[1:]

import OO_overlay as OO  # noqa: E402  (sets the tf22 argv/env and W24_C3_OUT before any W24 import)
import W24_sv_overlay as O  # noqa: E402

PRIVATE = OO.PRIVATE
OZ_STAGE = PRIVATE / 'chatgpt/OZ/oz-ap-tf22'
EK5_STAGE = PRIVATE / 'ek5-tf22'
PG_STAGE = PRIVATE / 'chatgpt/ET/r1-tf22/pg2/stock-qa-open'
NEMONA, ARVEN, PENNY = ('tr0040_friend-tr0040_00', 'tr0070_senior-tr0070_00', 'tr0050_junior-tr0050_00')
ARVEN_NPC, PENNY_NPC = 'npc_pld_w6t_pepper_00', 'npc_pld_w6t_botan_01'


def pg_npcs():
    m = json.loads((PG_STAGE / 'manifest.json').read_text(encoding='utf-8'))
    return [s['npc'] for s in m['sites']]


def mapping():
    return {
        'oz-ap-tf22-ozsv': (OZ_STAGE, {ARVEN_NPC: ARVEN, PENNY_NPC: PENNY, 'npc_pld_w6_nemona': NEMONA}),
        'ek5-tf22-ozsv': (EK5_STAGE, {'npc_pld_ek_estate_nemona': NEMONA}),
        'pg2-tf22-qaopen-ozsv': (PG_STAGE, {npc: NEMONA for npc in pg_npcs()}),
    }


def _variants(npc_keys):
    out = PRIVATE / 'w24' / 'oz-variants.json'
    merged = {npc: key for _, keys in npc_keys.values() for npc, key in keys.items()}
    out.write_text(json.dumps(merged, indent=1) + '\n', encoding='utf-8')
    return out


def patch(stages):
    cur = {}

    def _map(stage_dir, edition='violet'):
        return {npc: key.split('-')[0] for npc, key in cur['keys'].items()}
    O.map_dk = O.map_w25 = _map
    O.alias_row = OO.alias_row
    O.VARIANTS = _variants(stages)
    return cur


def build():
    stages = mapping()
    cur = patch(stages)
    res = []
    for name, (stage_dir, keys) in stages.items():
        if (O.OUT / name / 'sv-manifest.json').is_file():
            res.append({'stage': name, 'skipped': 'exists'})
            continue
        cur['keys'] = keys
        m = O.build('dk', stage_dir, name=name, rev='v3')
        got = {n: m['npcs'].get(n) for n in keys}
        if got != keys:
            raise ValueError(f'{name}: not every NPC converted: {got}')
        res.append({'stage': name, 'npcs': len(m['npcs']), 'templates': m['templates']})
    return res


def table():
    stages = mapping()
    patch(stages)
    a_schema, p_schema = O._schema(O.ASSET), O._schema(O.PLACEMENT)
    rows = []
    for name, (_, keys) in stages.items():
        mf = O.OUT / name / 'sv-manifest.json'
        if not mf.is_file():
            continue
        assets = {r['assetId']: r for r in a_schema.decode((O.OUT / name / 'romfs' / (O.ASSET + '.bin')).read_bytes())['root']}
        place = p_schema.decode((O.OUT / name / 'romfs' / (O.PLACEMENT + '.bin')).read_bytes())
        for g in place['values']:
            for r in g['root']:
                if r['id'] in keys:
                    info = assets[r['assetId']]['npcInfoList'][0]
                    rows.append((name, r['id'], keys[r['id']], info['objectTemplateId'], info['name']))
    return rows


if __name__ == '__main__':
    cmd = (_cli or ['build'])[0]
    if cmd == 'build':
        print(json.dumps(build(), indent=1))
    elif cmd == 'check':
        patch(mapping())
        for name in mapping():
            print(name, json.dumps(O.check(name))[:300])
    elif cmd == 'table':
        for row in table():
            print('\t'.join(map(str, row)))
