"""WJ r14: the first three SV in-game trades the player meets (Cortondo, Cascarrafa, Levincia), unmounted.

Stock Z-A does have NPC trades (side missions sub_004 Pikachu -> Heracross, sub_018 Lumiose Slowpoke -> Galarian Slowpoke,
sub_072), using the Box UI's exchange mode (BoxExchange / BoxExchangePresenter; texts msg_ui_box_npctrd_00..02, code
ref 0x2b4f194). But they live inside compiled event scripts (no trade data table; no trigger command takes a Pokémon),
and event scripts have no patch format here. So, per the lead's ruling, a trade becomes "show the asked species, then
receive": a talk row checks the party for the species (host predicate, like the gift step) and gives the reward
through the W7 give_pokemon step; the asked Pokémon stays with the player. A later host step could open the native
BoxExchange presenter and make it a real swap (design in WJ_r14_notes.md).
Input: BJ's Compass projection (w13/fixed-gifts-01). Writes private/wj-trades-01/{trades.json, manifest.json}.
Usage: WJ_trades.py [build]
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_gifts as G  # noqa: E402

KEYS = ('trade_t03_0872', 'trade_c02_0194', 'trade_c03_0093')      # Cortondo, Cascarrafa, Levincia
OUT = G.PRIVATE / 'wj-trades-01'


def build():
    import W17_dex as w
    remap = {int(d): s for d, s in json.loads(w.REMAP.read_text(encoding='utf-8'))['map'].items()}
    rows = {r['key']: r for r in json.loads(G.SRC.read_text(encoding='utf-8'))['acquisitions_and_battles']}
    flags = G.known_flags()
    out = []
    for key in KEYS:
        r = rows[key]
        pay, reward = r['trade']['payment'], G.operand(r, remap)
        out.append({'key': key, 'where': r['where'], 'gate_flag': r['source_flag_or_work_candidate'],
                    'gate_bound': r['source_flag_or_work_candidate'] in flags, 'done_flag': f'WJ_TRADE_{key.upper()}_DONE',
                    'show': {'species': remap.get(pay['sv_species'], pay['sv_species']), 'form': pay['form']},
                    'give_pokemon': reward,
                    'rows': [{'kind': 'talk', 'condition': {'on': r['source_flag_or_work_candidate'],
                                                            'off': f'WJ_TRADE_{key.upper()}_DONE',
                                                            'party_has': [pay['sv_species'], pay['form']]},
                              'commands': [{'command': 'give_pokemon (W7 host step)', 'operand': 'give_pokemon'},
                                           {'command': 8, 'set': f'WJ_TRADE_{key.upper()}_DONE'}]}]})
    body = json.dumps({'about': 'WJ r14 trades as show-then-receive (lead ruling); unmounted', 'trades': out},
                      ensure_ascii=False, indent=1).encode('utf-8')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'trades.json').write_bytes(body)
    (OUT / 'manifest.json').write_text(json.dumps({'layer': 'wj-trades-01', 'mounted': False,
                                                   'files': {'trades.json': sha256(body).hexdigest()}}, indent=1))
    return [(t['where'], t['show'], t['give_pokemon']['species'], t['give_pokemon']['level'], t['gate_flag'], t['gate_bound'])
            for t in out]


if __name__ == '__main__':
    for row in build():
        print(row)
