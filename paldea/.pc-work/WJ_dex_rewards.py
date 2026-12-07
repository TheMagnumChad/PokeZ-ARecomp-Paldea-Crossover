"""WJ r11: SV Pokédex rewards from the player's plain Violet (Compass carries no event scripts), mapped to Z-A items.

Sources (read-only):
  milestones   world/data/ui/pokedex/reward_data{,_dlc1,_dlc2}/*_array.bin (decoded by sv_source.read_layered + W9_flat
               schema: {pokedextype, capturenum, itemid, itemnum}) -> D:/Games/Paldea/temp/wj/sv-reward-data.json
  completion   event scripts (SI_sv_event_decode.py dumps, D:/Games/Paldea/temp/si/ev-*.txt): GIVE_ITEM calls in
               kizuna_ecology_e (Paldea, Jacq 'event_kizuna_bio_teacher': 632 x1), s1_sub_010 (Kitakami, tr0140
               ecology teacher: 2481 x1), s2_sub_010 (Blueberry, tr1060 principal: 1589 x1); kizuna_ecology_d gives
               15 x20 to the same teacher (checked below, flagged as Jacq's, not a dex grant).
  Z-A items    item_data active ids (D:/Games/Paldea/temp/wj/za-active-items.json) and W19/BI's map
               private/w19/items-01/BI_item_map.json (sv_item -> za_item, state stock_identity / staged).
Item rules (user): Pokémon materials dropped; TMs reusable (IJ); Tera Shards kept; Exp Candies / EV items map to Z-A.
Writes private/wj-dex-rewards-01/rewards.json (unmounted story-bridge data) + D:/Games/Paldea/temp/wj/dex-rewards.tsv.
"""
import csv
from hashlib import sha256
import json
from pathlib import Path
import re

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
TEMP = Path('D:/Games/Paldea/temp/wj')
SI = Path('D:/Games/Paldea/temp/si')
OUT = PRIVATE / 'wj-dex-rewards-01'
COMPLETION = {'paldea': ('kizuna_ecology_e', 'event_kizuna_bio_teacher'),
              'kitakami': ('s1_sub_010', 'event_npc_s1_sub_001_tr0140_t_ecology'),
              'blueberry': ('s2_sub_010', 'event_npc_s2_sub_010_tr1060_bbprincipal')}
GIVE = re.compile(r"S68A52B972B3AE11E\((\d+), (\d+), '([^']+)'\)")
REGION = {'reward_data': 'paldea', 'reward_data_dlc1': 'kitakami', 'reward_data_dlc2': 'blueberry'}
SIZE = {'paldea': 400, 'kitakami': 200, 'blueberry': 243}


def grants(event):
    return [(int(i), int(n), a) for i, n, a in GIVE.findall((SI / f'ev-{event}.txt').read_text(encoding='utf-8'))]


def main():
    sv = json.loads((TEMP / 'sv-reward-data.json').read_text(encoding='utf-8'))
    active = set(json.loads((TEMP / 'za-active-items.json').read_text()))
    bimap = {int(k): v for k, v in json.loads((PRIVATE / 'w19/items-01/BI_item_map.json').read_text(encoding='utf-8')).items()}

    def za(item):
        if item in active:
            return item, 'stock'
        m = bimap.get(item)
        if m and m.get('za_item'):
            return m['za_item'], m['state']
        return None, 'missing (no Z-A row, not staged by W19)'

    rows = []
    for table, entries in sv.items():
        region = REGION[table]
        for _, count, item, symbol, name, qty in entries:
            z, state = za(item)
            rows.append({'region': region, 'kind': 'milestone', 'caught': count, 'sv_item': item, 'symbol': symbol,
                         'name': name, 'qty': qty, 'za_item': z, 'za_state': state, 'giver': 'pokedex app (gauge)'})
    for region, (event, actor) in COMPLETION.items():
        g = grants(event)
        assert len(g) == 1 and g[0][2] == actor, (event, g)
        item, qty, _ = g[0]
        z, state = za(item)
        rows.append({'region': region, 'kind': 'completion', 'caught': SIZE[region], 'sv_item': item, 'symbol': '',
                     'name': {632: 'Shiny Charm', 2481: 'Glimmering Charm', 1589: 'Mark Charm'}.get(item, '?'),
                     'qty': qty, 'za_item': z, 'za_state': state, 'giver': f'{event} ({actor})'})
    jacq = grants('kizuna_ecology_d')
    assert jacq == [(15, 20, 'event_kizuna_bio_teacher')], jacq
    for r in rows:     # story-bridge flags: reached (host sets from the view's caught count) and got (trigger sets)
        tag = f"{r['region'][:3].upper()}_{r['caught']:03d}"
        r['flag_reached'], r['flag_got'] = f'CROSSOVER_DEX_RWD_{tag}_REACHED', f'CROSSOVER_DEX_RWD_{tag}_GOT'
    OUT.mkdir(parents=True, exist_ok=True)
    body = json.dumps({'about': 'WJ r11 SV Pokédex rewards -> Z-A (unmounted). Trigger: flag_reached && !flag_got -> '
                       'command 25 give [za_item, qty], command 8 set flag_got (XR_item_balls recipe).',
                       'rows': rows, 'jacq_other': {'event': 'kizuna_ecology_d', 'gives': [15, 20]}},
                      ensure_ascii=False, indent=1).encode('utf-8')
    (OUT / 'rewards.json').write_bytes(body)
    (OUT / 'manifest.json').write_text(json.dumps({'layer': 'wj-dex-rewards-01', 'mounted': False,
                                                   'files': {'rewards.json': sha256(body).hexdigest()}}, indent=1))
    with (TEMP / 'dex-rewards.tsv').open('w', encoding='utf-8', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t')
        wr.writeheader()
        wr.writerows(rows)
    missing = sorted({(r['sv_item'], r['symbol'] or r['name']) for r in rows if r['za_item'] is None})
    return {'rows': len(rows), 'by_region': {k: sum(r['region'] == k for r in rows) for k in SIZE},
            'missing_items': missing, 'staged_by_w19': sorted({r['sv_item'] for r in rows if r['za_state'] == 'staged'})}


if __name__ == '__main__':
    print(json.dumps(main(), ensure_ascii=False))
