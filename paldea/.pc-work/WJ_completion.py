"""WJ r12: what counts toward Paldea / Kitakami / Blueberry completion in the port, and which numbered species the port
cannot give the player today. Static; writes D:/Games/Paldea/temp/wj/completion.json.

Counts toward completion (native rule, round 7): species of the view's rows caught (any form; forms add nothing),
target = rows minus pokedex_not_complete_target species (150/719/807, none in an SV view). Compass's extra species
with no regional number and the 36 03-c forms do not change any target.
Obtainable today: Z-A encounter rows the port mounts (XT's wild + city layers: stock Z-A rows + Paldea spawns, keyed by
Z-A slot) + Compass gifts/trades (BJ's rows; staged, not proven in game) + evolution forward and eggs backward from those
(Violet evolution table). Kitakami and Blueberry worlds are not in the port yet, so their wild tables count only
where the same species also spawns in Paldea or Lumiose.
"""
from collections import defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W17_dex as w  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
LAYERS = ('xt-wild-paldea-02', 'xt-city-spawns-05')
SPECIES = PRIVATE / 'w13/compass-consumers-01/species.json'
VIEWS = PRIVATE / 'w17-dex-order-01/data/w17-dex-views-wj.txt'
OUT = Path('D:/Games/Paldea/temp/wj/completion.json')
REGIONS = {'paldea': 2, 'kitakami': 3, 'blueberry': 4}


def main():
    import W5R_build as w5r
    import W12_svpersonal as P
    schema, _, _ = w5r.table('encount')
    remap = {int(d): s for d, s in json.loads(w.REMAP.read_text(encoding='utf-8'))['map'].items()}
    dev_of = {s: d for d, s in remap.items()}
    spawn = set()
    for lay in LAYERS:
        raw = (PRIVATE / lay / 'romfs' / (w5r.TABLE_PATHS['encount'] + '.bin')).read_bytes()
        spawn |= {dev_of.get(r['devNo'], r['devNo']) for r in w5r.rows_of(schema.decode(raw, enum_names=False)) if r['devNo']}
    gifts = set()
    for k in json.loads(SPECIES.read_text(encoding='utf-8'))['species']:
        if {'compass_gift', 'compass_trade'} & set(k['sources']):
            gifts.add(int(k['key'].split('-')[0]))
    evo, pre = defaultdict(set), defaultdict(set)
    for r in P.decode_sv():
        for e in r.get('evo_table') or []:
            if e.get('species'):
                evo[r['species']['species_index']].add(e['species'])
                pre[e['species']].add(r['species']['species_index'])
    have = set(spawn | gifts)
    while True:
        new = {b for a in have for b in evo[a]} | {a for b in have for a in pre[b]}
        if new <= have:
            break
        have |= new
    names = w.msg(w.SV_FILES, 'message', 'English', 'monsname')[0]
    rows = defaultdict(list)
    for line in VIEWS.read_text().splitlines():
        v, n, s, _ = map(int, line.split())
        rows[v].append((n, dev_of.get(s, s)))
    out = {'source_counts': {'spawn_species': len(spawn), 'gift_trade_species': len(gifts), 'obtainable_species': len(have)}}
    for region, view in REGIONS.items():
        missing = [(n, d, names.text('MONSNAME_%03d' % d)) for n, d in rows[view] if d not in have]
        out[region] = {'rows': len(rows[view]), 'target': len(rows[view]), 'not_obtainable_today': missing}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    return {'sources': out['source_counts'],
            **{r: {'target': out[r]['target'], 'missing': len(out[r]['not_obtainable_today']),
                   'first10': [x[2] for x in out[r]['not_obtainable_today'][:10]]} for r in REGIONS}}


if __name__ == '__main__':
    print(json.dumps(main(), ensure_ascii=False))
