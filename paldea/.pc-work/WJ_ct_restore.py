"""WJ r25: projection-03avns = WJ_ct_allver's 03avn + SV's stock DLC grid records for the 10 species that Compass removed
from the Kitakami / Blueberry dex grids but still spawns there (Compass-internal mismatch, temp/wj/r24-spawns-without-dex.json).

Kitakami: Pikachu 25, Stantler 234, Seedot 273, Nuzleaf 274, Whiscash 340, Pachirisu 417, Orthworm 944, Toedscool 1006 (dev).
Blueberry: Minccino 572, Cinccino 573.
For each, if the Compass table has no record of that species, the stock table's records for it are appended (as one extra
row). Everything else is CT's code via WJ_ct_allver (all-versions gate + National-only rows). CT's file is unchanged.
Output: chatgpt/CT/{ws}w17-sv-pokedex-03-<edition>-<profile>-projection-03avns-seal-01
Usage: WJ_ct_restore.py stage compass [--edition E]
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_ct_allver as av            # noqa: E402

ct = av.ct
RESTORE = {'kitakami': [25, 234, 273, 274, 340, 417, 944, 1006], 'blueberry': [572, 573]}
PROJECTION = 'projection-03avns'
RESTORED = {}
_source_data = ct.source_data


def source_data_restored(layer, languages):
    decoded, names, owners = _source_data(layer, languages)
    if layer is None:
        return decoded, names, owners
    from W13_compass_consumers import DEX
    stock, _, _ = _source_data(None, languages)
    for region, devs in RESTORE.items():
        table = ct.POKEDEX + DEX[region]
        have = {rec['devNo'] for row in decoded[table] for rec in row['distribution_data_list']}
        add = [rec for row in stock[table] for rec in row['distribution_data_list']
               if rec['devNo'] in devs and rec['devNo'] not in have]
        RESTORED[region] = {d: sum(r['devNo'] == d for r in add) for d in devs}
        if add:
            decoded[table] = list(decoded[table]) + [{'distribution_data_list': add}]
    return decoded, names, owners


def install():
    av.install(national=True)
    ct.source_data = source_data_restored
    ct.PROJECTION = PROJECTION


if __name__ == '__main__':
    cmd, profile, *rest = sys.argv[1:]
    av.W17_edition.resolve(rest)
    assert cmd == 'stage' and profile != 'stock', 'compass profiles only (stock already has these records)'
    install()
    print(json.dumps(ct.stage(profile) | {'national_added': av.NATIONAL_ADDED, 'restored': RESTORED}))
