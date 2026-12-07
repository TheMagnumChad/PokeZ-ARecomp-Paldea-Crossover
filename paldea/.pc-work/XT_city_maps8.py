"""XT round 31: maps of the DLC towns with XT_city_spawns_dlc3's inland water (dk4/db4) -> temp/xt/city5-<code>.png.
Same as XT_city_maps7's DLC branch, plus dlc3's water stamp (M5 draws with C5.stamp_water, wrapped here).
Usage: XT_city_maps8.py kitakami|blueberry"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XT_city_maps as M3  # noqa: E402
import XT_city_maps5 as M5  # noqa: E402
import XT_city_spawns5 as C5  # noqa: E402
import XT_city_spawns_dlc3 as D3  # noqa: E402

if __name__ == '__main__':
    region = sys.argv[1]
    r, _ = D3.D.setup(region)
    D3.wrap_stamp(D3.levels(region))
    towns = {t: c for t, (c, _) in r['towns'].items()}
    subs = [("img.save(T / f'city2-{code}.png')", "img.save(T / f'city5-{code}.png')", 1),
            ("r['area'] == 'p1_wrlv'", f"r['area'] == '{r['area']}'", 2)]
    src = Path(M3.__file__).read_text(encoding='utf-8')
    for a, b, n in subs:
        assert src.count(a) == n, a
        src = src.replace(a, b)
    p = Path(f'D:/Games/Paldea/temp/xt/_maps8_{region}_tmp.py')
    p.write_text(src, encoding='utf-8')
    M5.M3 = type(M3)('XT_city_maps_r31')
    M5.M3.__file__ = str(p)
    try:
        M5.ALL.clear(); M5.ALL.update(towns)
        m = M5.module()
        m.ALL, m.stamp_water = M5.ALL, C5.stamp_water
        m.main()
    finally:
        p.unlink()
