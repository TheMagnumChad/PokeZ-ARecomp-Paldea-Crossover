"""WA: the item step's own picnic-ingredient map (SV item id -> Z-A item id), so WA_item_build* no longer reads the
reference-only IF picker manifest. Same rule as IF_recipe_picker.items(), recomputed here from:
  - SV's IngredientType / SeasoningType arrays (58 SV ingredient items; copied below, as SV's script holds them),
  - W19's item map for the 5 Herba Mystica (W19 already stages them),
  - the 53 free Z-A ids IF chose for the rest (same order: ascending SV id).
No ROM read. Cross-checks: IF_recipe_picker constants and, if present, IF's staged manifest item_map (both must match).
  python -B WA_picnic_map.py [--w19-map <W19_item_map.json>] [--out <json>]   (default out: private/wa/picnic-map-01.json)
  then:  WA_item_build6.py ... --picnic <that json>
"""
import argparse, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
W19_MAP = PRIVATE / 'w19/items-02-violet-reference-1146d59de12a57b4/W19_item_map.json'
OUT = PRIVATE / 'wa/picnic-map-01.json'
IF_MANIFEST = PRIVATE / 'IF/picker-02/manifest.json'

FILLING_ITEM = {**{n: 1906 + n for n in range(3, 36)}, 36: 1945, 37: 1946}
CONDIMENT_ITEM = {**{n: 1888 + n for n in range(1, 16)}, 16: 1942, 17: 1943, 18: 1944,
                  19: 1904, 20: 1905, 21: 1906, 22: 1907, 23: 1908}
HERBA = range(1904, 1909)
NEW_IDS = [*range(1844, 1857), 1887, *range(2138, 2156), *range(2290, 2311)]


def build(w19_map):
    wanted = sorted(set(FILLING_ITEM.values()) | set(CONDIMENT_ITEM.values()))
    assert len(wanted) == 58, len(wanted)
    item_of = {i: w19_map[str(i)]['za_item'] for i in HERBA}
    fresh = [i for i in wanted if i not in item_of]
    assert len(fresh) == len(NEW_IDS) == 53
    item_of.update(zip(fresh, NEW_IDS))
    return {str(k): v for k, v in sorted(item_of.items())}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--w19-map', default=str(W19_MAP)); ap.add_argument('--out', default=str(OUT))
    a = ap.parse_args()
    m = build(json.loads(Path(a.w19_map).read_text(encoding='utf-8')))
    checks = {}
    try:
        sys.path.insert(0, str(HERE))
        import IF_recipe_picker as IF
        checks['if_constants'] = (IF.FILLING_ITEM, IF.CONDIMENT_ITEM, list(IF.HERBA), IF.NEW_IDS) == \
                                 (FILLING_ITEM, CONDIMENT_ITEM, list(HERBA), NEW_IDS)
    except ImportError:
        checks['if_constants'] = 'IF_recipe_picker absent'
    if IF_MANIFEST.is_file():
        checks['if_manifest'] = json.loads(IF_MANIFEST.read_text(encoding='utf-8'))['item_map'] == m
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'about': 'SV picnic ingredient item -> Z-A item (WA_picnic_map.py); private, not packaged',
                               'item_map': m, 'checks': checks}, indent=1))
    print(json.dumps({'out': str(out), 'items': len(m), **checks}))


if __name__ == '__main__':
    main()
