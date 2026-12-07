"""WJ r12: rewards-02 = rewards-01 (WJ_dex_rewards.py) with the lead's substitutions (2026-12-04, lead's until the user says
otherwise). Static; writes private/wj-dex-rewards-02/rewards.json (unmounted) + D:/Games/Paldea/temp/wj/dex-rewards-02.tsv.

  PP Up 51 -> Exp. Candy L 1127, PP Max 53 -> Exp. Candy XL 1128 (user dropped PP items from pickups)
  Stardust 90 / Star Piece 91 / Comet Shard 583 -> the Z-A sell item (pocket of Nugget 92) nearest in price to the SV item
  Ability Capsule 645 -> Bottle Cap 795, Ability Patch 1606 -> Gold Bottle Cap 796: Z-A has no ability system and W22's
      passives are hard-wired per species (W22_passives.md), so neither item would have a use
  Mark Charm 1589 -> held (open), row kept with za_item null
JT's five proposed same-id rows (51, 90, 91, 583, 645; JT_raids.md "KB rewards") are not needed for dex rewards after
these substitutions; the report says so per item so JT can apply the same mapping to raids or keep its rows.
"""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
TEMP = Path('D:/Games/Paldea/temp/wj')
SRC = PRIVATE / 'wj-dex-rewards-01/rewards.json'
OUT = PRIVATE / 'wj-dex-rewards-02'
FIXED = {51: (1127, 'PP items dropped by the user; nearest progression item'),
         53: (1128, 'PP items dropped by the user; nearest progression item'),
         645: (795, 'no ability system in Z-A (W22 passives are per species); Bottle Cap'),
         1606: (796, 'no ability system in Z-A (W22 passives are per species); Gold Bottle Cap')}
BY_PRICE = (90, 91, 583)
HOLD = {1589: 'Mark Charm: held by the lead (open)'}
JT_ROWS = {51, 90, 91, 583, 645}


def prices():
    import BI_items as B
    from sv_source import read_layered
    from W9_archive import Game
    from W9_flat import Schema
    src = read_layered([B.SV_ITEMS + '.bin', B.SV_ITEMS + '.bfbs'], None, seconds=300, limit=1 << 30)
    sv = {r['Id']: r['Price'] for r in Schema(src[B.SV_ITEMS + '.bfbs'][1]).decode(src[B.SV_ITEMS + '.bin'][1], enum_names=False)['values']}
    with Game('za') as g:
        rows = B.indexed(B.tables(g.read(B.ZA_ITEMS)), lambda row: B.scalar(row, 0))
    za = {i: (B.scalar(r, 1), B.scalar(r, 4)) for i, r in rows.items()}       # id -> (pocket, price)
    return sv, za


def main():
    old = json.loads(SRC.read_text(encoding='utf-8'))
    sv, za = prices()
    pocket = za[92][0]                                 # Nugget's pocket = Z-A's sell items
    sellers = {i: p for i, (pk, p) in za.items() if pk == pocket and p > 0}
    names = {}
    from W17_dex import msg
    bank = msg(Path('D:/Games/Paldea/pc-agent-20261114/private/w9/za/files'), 'ik_message', 'English', 'itemname')[0]
    name = lambda i: bank.text('ITEMNAME_%d' % i) if bank.get('ITEMNAME_%d' % i) else f'item {i}'
    subs = {}
    for item in BY_PRICE:
        target = min(sellers, key=lambda i: (abs(sellers[i] - sv[item]), i))
        subs[item] = (target, f'nearest Z-A sell item by price: SV {sv[item]} vs Z-A {sellers[target]}')
    subs.update(FIXED)
    rows, report = [], []
    for r in old['rows']:
        r = dict(r)
        item = r['sv_item']
        if item in subs:
            new, why = subs[item]
            report.append({'old_item': item, 'old_name': r['symbol'] or r['name'], 'new_item': new, 'new_name': name(new),
                           'why': why, 'jt_row_needed_for_dex': False if item in JT_ROWS else ''})
            r.update(za_item=new, za_state='substituted (lead 2026-12-04)', substitute_for=item)
        elif item in HOLD:
            r.update(za_item=None, za_state='held: ' + HOLD[item])
        if r['kind'] == 'completion':     # Paldea 400 / Kitakami 200 share their count with the last milestone
            tag = r['region'][:3].upper()
            r['flag_reached'], r['flag_got'] = f'CROSSOVER_DEX_RWD_{tag}_DONE_REACHED', f'CROSSOVER_DEX_RWD_{tag}_DONE_GOT'
        rows.append(r)
    assert len({r['flag_reached'] for r in rows}) == len(rows), 'flag names collide'
    assert all(r['za_item'] is not None or r['sv_item'] in HOLD for r in rows)
    OUT.mkdir(parents=True, exist_ok=True)
    body = json.dumps({'about': old['about'] + ' rewards-02: lead substitutions applied.', 'rows': rows,
                       'substitutions': {str(k): v for k, v in subs.items()}, 'jacq_other': old['jacq_other']},
                      ensure_ascii=False, indent=1).encode('utf-8')
    (OUT / 'rewards.json').write_bytes(body)
    (OUT / 'manifest.json').write_text(json.dumps({'layer': 'wj-dex-rewards-02', 'mounted': False,
                                                   'files': {'rewards.json': sha256(body).hexdigest()}}, indent=1))
    uniq = {(x['old_item'], x['new_item']): x for x in report}.values()
    with (TEMP / 'dex-rewards-02.tsv').open('w', encoding='utf-8', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(next(iter(uniq))), delimiter='\t')
        wr.writeheader()
        wr.writerows(uniq)
    return {'rows': len(rows), 'substituted_rows': len(report), 'map': [(x['old_name'], x['new_name'], x['why']) for x in uniq],
            'held': [r['name'] for r in rows if r['sv_item'] in HOLD]}


if __name__ == '__main__':
    print(json.dumps(main(), ensure_ascii=False))
