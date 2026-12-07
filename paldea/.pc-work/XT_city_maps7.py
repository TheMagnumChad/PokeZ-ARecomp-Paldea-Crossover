"""XT round 29: city-spawn maps -> D:/Games/Paldea/temp/xt/city4-<code>.png (XT_city_maps5 unchanged otherwise).
  paldea:    all 13 towns; table = city3-<code>.tsv (17 spots moved onto the navmesh, -05n) where it exists, else
             city2-<code>.tsv; the Pokemon League (w03) drawn on its CLIPPED footprint (XT_city_spawns6b, -06b).
  kitakami / blueberry: the DLC towns of XT_city_spawns_dlc (same raster as their build: region ground index,
             DLC Centers and fly points).
Usage: XT_city_maps7.py paldea|kitakami|blueberry"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XT_city_spawns as C1  # noqa: E402
import XT_city_spawns4 as C4  # noqa: E402
import XT_city_maps as M3  # noqa: E402
import XT_city_maps5 as M5  # noqa: E402
import XT_wild_towns as XTS  # noqa: E402

T = C1.T


def table(code):
    p = T / f'city3-{code}.tsv'
    return p if p.exists() else T / f'city2-{code}.tsv'


if __name__ == '__main__':
    region = sys.argv[1]
    subs = [("img.save(T / f'city2-{code}.png')", "img.save(T / f'city4-{code}.png')", 1),
            ("open(T / f'city2-{code}.tsv', encoding='utf-8')", "open(TABLE(code), encoding='utf-8')", 1)]
    if region == 'paldea':
        import XT_city_spawns6b as C6B
        _, tris = C6B.league_tris()
        XTS.TOWNS = set(XTS.TOWNS) | {'a_w03'}
        orig = XTS.footprints
        XTS.footprints = lambda: {**orig(), 'a_w03': ('Pokemon League', tris)}
        C4.CELL4.update({'a_w03': 2.0})
        towns = {**C1.TOWNS, **C4.TOWNS4, 'a_w03': 'w03'}
    else:
        import XT_city_spawns_dlc as D
        r, _ = D.setup(region)
        towns = {t: c for t, (c, _) in r['towns'].items()}
        subs.append(("r['area'] == 'p1_wrlv'", f"r['area'] == '{r['area']}'", 2))
    src = Path(M3.__file__).read_text(encoding='utf-8')
    for a, b, n in subs:
        assert src.count(a) == n, (a, src.count(a))
        src = src.replace(a, b)
    p = Path(f'D:/Games/Paldea/temp/xt/_maps7_{region}_tmp.py')
    p.write_text(src, encoding='utf-8')
    M5.M3 = type(M3)('XT_city_maps_r29')
    M5.M3.__file__ = str(p)
    try:
        M5.ALL.clear(); M5.ALL.update(towns)
        m = M5.module()
        m.ALL, m.TABLE = M5.ALL, table
        m.main()
    finally:
        p.unlink()
