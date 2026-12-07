"""WJ r22: static check of the Compass profile of the Pokédex (VT12 request temp/vt/requests/wj-pokedex-compass.md).

Static only; reads stages, never the Compass ZIP. Checks:
  * CT's habitat seals (the stage WJ's habitat layers sit on), compass vs stock, against VT's counts:
    distribution keys Paldea 439/356, Kitakami 156/155, Blueberry 245/181; Paldea blacklist 23/148.
  * w13 compass-consumers-01 agrees with the compass seal.
  * The Compass applied tree has no personal table, so the regional dex numbers and order (w17-dex-order-01,
    Violet personal slots 2/3/4 -> 400/200/243) are the same in both profiles.
  * wj-habitat-time-02 is built on the compass seal, and lists the Compass-added Paldea keys it carries
    (the in-game proof candidates: open the Paldea dex and look for one).
Writes D:/Games/Paldea/temp/wj/compass-dex-check.json.
"""
import json
from pathlib import Path

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
CT = PRIVATE / 'chatgpt/CT/w17-sv-pokedex-03-violet-{}-projection-03-seal-01/map-distribution.json'
CONSUMERS = PRIVATE / 'w13/compass-consumers-01/dex-distribution.json'
APPLIED = PRIVATE / 'w13/compass-applied/violet-fixture/romfs'
HAB = PRIVATE / 'wj-habitat-time-02'
WANT = {'compass': {'paldea': (439, 23), 'kitakami': (156, 0), 'blueberry': (245, 0)},
        # stock raw keys are 356/155/181 (checked via consumers below); CT's projection drops blacklisted forms and
        # records not flagged for the edition, leaving 343/153/179 in the stock seal (pinned 2026-12-04).
        'stock': {'paldea': (343, 148), 'kitakami': (153, 31), 'blueberry': (179, 36)}}
RAW_STOCK = {'paldea': 356, 'kitakami': 155, 'blueberry': 181}


def load(p):
    return json.loads(p.read_text(encoding='utf-8'))


def main():
    res, ok = {}, True
    for prof, want in WANT.items():
        regions = load(Path(str(CT).format(prof)))['regions']
        for r, (keys, bl) in want.items():
            got = (len(regions[r]['entries']), len(regions[r]['blacklist']))
            good = got[0] == keys and (bl is None or got[1] == bl)
            ok &= good
            res[f'{prof}:{r}'] = {'keys': got[0], 'blacklist': got[1], 'ok': good}
    cons = load(CONSUMERS)['regions']
    comp = load(Path(str(CT).format('compass')))['regions']
    for r in cons:
        good = cons[r]['compass_keys'] == len(comp[r]['entries']) and cons[r]['stock_keys'] == RAW_STOCK[r]
        ok &= good
        res[f'consumers:{r}'] = good
    personal = [p.relative_to(APPLIED).as_posix() for p in APPLIED.rglob('*') if 'personal' in p.name]
    ok &= not personal
    res['compass_personal_files'] = personal
    base = load(HAB / 'manifest.json')['base']
    ok &= base.endswith('compass-projection-03-seal-01')
    hab = load(HAB / 'data/paldea-habitat.json')
    added = [row['key'] for row in cons['paldea']['rows'] if row['status'] == 'added']
    carried = [k for k in added if k in hab]
    res['habitat_layer'] = {'base': base, 'paldea_added': len(added), 'carried_in_habitat': len(carried),
                            'proof_candidates': carried[:10]}
    res['ok'] = bool(ok)
    out = Path('D:/Games/Paldea/temp/wj/compass-dex-check.json')
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(res))
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
