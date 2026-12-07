"""XR11: xr-height-all-03 (strict) / -03f (floor) = XR_height_all2 with the lead's ruling of 2026-12-04: the Eevee family
follows the DEX (each Eeveelution to its own dex height by bone-based body height); family consistency is a measuring
sanity check, never an override. Eeveelutions keep the 'body' rule (tail/mane/ear joints out); no family factor.
Prints the species whose factor differs from -02 / -02f. Usage: XR_height_all3.py"""
import csv, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_height_all2 as H  # noqa: E402

X = Path('D:/Games/Paldea/temp/xr')


def factors(name):
    with open(X / f'{name}.tsv', encoding='utf-8') as fh:
        return {(r['src'], r['folder']): (r['name'], r['factor'], r['new_m']) for r in csv.DictReader(fh, delimiter='\t')}


rs = H.rows()                       # Eeveelutions still measured by 'body' (forced in rows)
H.EEVEE = set()                     # no family factor in build
floor_m = sorted((r for r in rs if r['src'] == 'stock' and 0.7 <= r['ratio'] <= 1.4), key=lambda r: r['now_m'])[0]['now_m']
H.build('xr-height-all-03', rs)
H.build('xr-height-all-03f', rs, floor_m)
for old, new in (('xr-height-all-02', 'xr-height-all-03'), ('xr-height-all-02f', 'xr-height-all-03f')):
    a, b = factors(old), factors(new)
    print(new, 'factor changed vs', old, [(b[k][0], a[k][1], b[k][1], b[k][2]) for k in b if a.get(k, (0, 0))[1] != b[k][1]])
