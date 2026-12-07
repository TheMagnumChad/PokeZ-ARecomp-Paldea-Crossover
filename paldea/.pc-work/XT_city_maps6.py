"""XT round 28: redraw the city-spawn maps of ALL thirteen towns (v3's three, -05's nine, -06's Pokemon League) from
their city2-<code>.tsv tables into D:/Games/Paldea/temp/xt/city3-<code>.png. XT_city_maps5 unchanged otherwise.
Usage: XT_city_maps6.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XT_city_spawns as C1  # noqa: E402
import XT_city_spawns4 as C4  # noqa: E402
import XT_city_maps as M3  # noqa: E402
import XT_city_maps5 as M5  # noqa: E402
import XT_wild_towns as XTS  # noqa: E402

TOWNS6 = {'a_w03': 'w03'}

if __name__ == '__main__':
    XTS.TOWNS = set(XTS.TOWNS) | set(TOWNS6)
    C4.CELL4.update({t: 2.0 for t in TOWNS6})
    src = Path(M3.__file__).read_text(encoding='utf-8')
    a, b = "img.save(T / f'city2-{code}.png')", "img.save(T / f'city3-{code}.png')"
    assert src.count(a) == 1
    orig = M3.__file__
    p = Path('D:/Games/Paldea/temp/xt/_maps6_tmp.py')
    M5.M3 = type(M3)('XT_city_maps_r28')
    M5.M3.__file__ = str(p)
    p.write_text(src.replace(a, b), encoding='utf-8')
    try:
        M5.ALL.clear(); M5.ALL.update({**C1.TOWNS, **C4.TOWNS4, **TOWNS6})
        m = M5.module()
        m.ALL = M5.ALL
        m.main()
    finally:
        p.unlink()
