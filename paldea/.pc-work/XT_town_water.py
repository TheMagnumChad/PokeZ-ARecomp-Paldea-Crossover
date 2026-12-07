"""XT round 18: water objects in SV town scenes (fountains, spouts, pools, water wheels / elevators, water sources,
water-surface models) -> D:/Games/Paldea/temp/xt/town-water.tsv (town, scene, name, models, x, y, z). Root world
position only (VY_action_points' reader). Static.  Usage: XT_town_water.py"""
import csv, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import BZ_transitions as bz  # noqa: E402
import W4_scene_write as W  # noqa: E402
import W6C_scene as S6  # noqa: E402
import VY_action_points as AP  # noqa: E402
import VY_templates as T  # noqa: E402

WATER = re.compile(r'fountain|spout|pool\d|waterwheel|waterelevator|watersource|water(surface|way)?\d|canal|pond', re.I)


def main():
    import W4V_layers as L
    ps = [f'{T.UO}/town_{c}_field_streaming_{x}_/town_{c}_field_streaming_{x}_0.trscn' for c in AP.TOWNS for x in 'sml']
    ps += [f'{T.UO}/town_c03_0{i}_field_streaming_{x}_/town_c03_0{i}_field_streaming_{x}_0.trscn' for i in (1, 2, 3) for x in 'sml']
    got = {}
    for i in range(0, len(ps), 40):
        got.update(L.violet(ps[i:i + 40]))
    rows = []
    for p in ps:
        b = got.get(p)
        if b is None or len(bytes(b)) < 200:
            continue
        town = re.search(r'town_(c\d\d|t\d\d)', p).group(1)
        for o in W.parse(bytes(b))['objects']:
            models = ';'.join(m.split('/')[-1] for m in sorted(T.models(o)))
            nm = S6.name(o) or ''
            if not (WATER.search(nm) or WATER.search(models)) or 'drinkingfountain' in nm + models:
                continue
            try:
                rp = S6.pose(o)
            except Exception:
                rp = None
            if (not rp or rp[2] is None) and o['type'] == 'trinity_ObjectTemplate':
                rp = bz.srt(bz.reader(o['payload']).root, o['type'])
            if rp and rp[2] is not None:
                rows.append([AP.TOWNS[town], p.split('/')[-2].rstrip('_'), nm, models, *(f'{v:.2f}' for v in rp[2])])
    out = Path('D:/Games/Paldea/temp/xt/town-water.tsv')
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter='\t')
        w.writerow(['town', 'scene', 'name', 'models', 'x', 'y', 'z'])
        w.writerows(rows)
    for r in rows:
        print(*r[:1], *r[2:4], *r[4:])


if __name__ == '__main__':
    main()
