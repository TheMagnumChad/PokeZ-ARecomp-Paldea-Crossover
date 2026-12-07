"""XN round 25: town NPCs (DT) under XN_patches/DT_town_npcs_v3.patch (read-only simulation of its lookup).
Per DT placement: SV appearance pick -> v3 key / template id (W24_convert3 cast from chars3g-xna3full-01) vs the
staged v2 base key; pack exists; XU seated spawner. -> D:/Games/Paldea/temp/xn/dt-variants.tsv
    XN_dt_table.py [release ...]   (default dt-combined-a01 dt-mesagoza-city-a02)"""
import collections, json, os, sys
from pathlib import Path
os.environ['W24_C3_OUT'] = 'chars3g-xna3full-01'
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_convert3 as C3  # noqa: E402

DT = Path('D:/Games/Paldea/pc-agent-20261114/private/chatgpt/DT')
SEATED = set(json.loads(Path('D:/Games/Paldea/temp/xu/seated-spawners.json').read_text()))


def main(rels):
    lookup = {}
    for key, row in C3.keys().items():
        for race in row['variant']['races']:
            lookup[(row['char']['ccdatam'], race)] = (key, row['template_id'])
    out = ['release\ttown\tplacement\tSV pick\tv2 key (now)\tv3 key\ttemplate\tpack\tseated']
    c = collections.Counter()
    for rel in rels:
        for r in json.loads((DT / rel / 'placements.json').read_text(encoding='utf-8')):
            k = lookup.get((r['descriptor'], r['appearance']))
            key, tid = k if k else ('-', '-')
            ok = (C3.ROOT / key / 'pack-manifest.json').is_file() if k else False
            seat = r['spawner'] in SEATED
            c[(r['town'], 'race' if '-race' in key else 'base' if k else 'NONE', ok)] += 1
            c[('seated', seat)] += 1
            out.append(f"{rel}\t{r['town']}\t{r['id']}\t{r['appearance']}\t{r['key']}\t{key}\t{tid}\t{ok}\t{seat}")
    p = Path('D:/Games/Paldea/temp/xn/dt-variants.tsv')
    p.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(p, len(out) - 1)
    for k in sorted(c, key=str):
        print(k, c[k])


if __name__ == '__main__':
    main(sys.argv[1:] or ['dt-combined-a01', 'dt-mesagoza-city-a02'])
