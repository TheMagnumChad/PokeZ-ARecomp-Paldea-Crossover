"""XN round 23: SV per-NPC colours of the first-hour generic classes (read-only table).
Per base pack: the race template ids the converter built (race00 = base pack, race01-03 = -raceNN packs, each with SV's
own skin/hair/eye values written in), skin lit LCh per race (face_skin layer 1 x albedo), and SV's own per-placement
picks (world_trainer scenes, W24_race picks) per race.   -> D:/Games/Paldea/temp/xn/generic-tone.tsv"""
import collections, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
import W24_convert as V, W24_race as R, XN_skin_lch as SL  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
REL = PRIV / 'w24/chars3g-rel-03'
from XN_first_hour import CAST  # noqa: E402


def main():
    _, pm = V.toolkit()
    picks = collections.Counter(p['entry'] for p in json.loads(R.PICKS.read_text()).values())
    cast = {v['folder']: v for v in json.load(open(PRIV / 'w24/cast.json'))}
    out = ['class\tpack\trace\ttemplate\tskin L/C/h\tSV placements']
    for who, keys in CAST.items():
        for key in keys:
            man = json.loads((REL / key / 'pack-manifest.json').read_text())
            f = SL.face(key, pm)
            folder, stem = key.split('-')[0], key.split('-')[1]
            var = next((v for v in cast[folder]['variants'] if any(r.startswith(stem + '_race') for r in v['races'])), None)
            races = sorted({r[len(stem) + 1:len(stem) + 7] for r in var['races']}) if var else ['-']
            for race in races:
                rk = key if race in ('race00', '-') else f'{key}-{race}'
                rm = REL / rk / 'pack-manifest.json'
                tid = json.loads(rm.read_text())['template']['id'] if rm.is_file() else 'NOT BUILT'
                skin = '-'
                if f and var:
                    ent = next(r for r in var['races'] if r.startswith(f'{stem}_{race}'))
                    v = R.race_material_values(var, ent)[0].get('face_skin', {}).get('vec', {}).get('BaseColorLayer1')
                    skin = '/'.join(str(round(float(x))) for x in SL.lch(np.array([v[c] for c in 'XYZ']) * f[0])) if v else 'no race values'
                elif f:
                    skin = '/'.join(str(round(float(x))) for x in SL.lch(f[1] * f[0]))
                n = sum(c for e, c in picks.items() if e.startswith(f'{stem}_{race}'))
                out.append(f'{who}\t{key}\t{race}\t{tid}\t{skin}\t{n}')
    p = Path('D:/Games/Paldea/temp/xn/generic-tone.tsv')
    p.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(p, len(out) - 1)


if __name__ == '__main__':
    main()
