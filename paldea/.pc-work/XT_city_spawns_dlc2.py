"""XT round 30: xt-city-spawns-dk2 / -db2 = XT_city_spawns_dlc (dk1/db1) with one fix: a species passes only through a
form SV actually places in the region and that the port has (no form-0 fallback).
Found by XT_version_check: Blueberry's Vulpix is Alolan (37-1) in SV; the port has no 37-1 model, the v3 rule fell back
to form 0, so db1 put Kanto Vulpix in Blueberry towns. Forms now include biome-wide rows (empty area list), as the
level/form pick already does (XT_city_spawns5), and `forms or {0}` becomes `forms`.
Usage: XT_city_spawns_dlc2.py kitakami|blueberry
"""
import os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XT_city_spawns4 as C4  # noqa: E402
import XT_city_spawns5 as C5  # noqa: E402
import XT_city_spawns_dlc as D  # noqa: E402

D.REG['kitakami']['out'] = 'xt-city-spawns-dk2'
D.REG['blueberry']['out'] = 'xt-city-spawns-db2'
FIX = [("                     and (regional or set(int(a) for a in r['area'].replace('.', ',').split(',') if a) & set(areas))}",
        "                     and (regional or not r['area'] or set(int(a) for a in r['area'].replace('.', ',').split(',') if a) & set(areas))}", 1),
       ("for f in (forms or {0}))", "for f in forms)", 1)]

if __name__ == '__main__':
    region = sys.argv[1]
    r, SN = D.setup(region)
    C4.SUBS.extend(FIX)
    assert not (D.PRIV / r['out']).exists(), r['out']
    D.pools(region)
    C5.module().main()
    D.finish(region, r, SN)
    SN.main(r['out'], r['out'] + 'k2', 80.0)
