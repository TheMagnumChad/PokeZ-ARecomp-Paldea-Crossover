"""XT round 28: private/xt-city-spawns-06 = xt-city-spawns-05s (all twelve towns, short names) + the remaining Paldea
settlement with a footprint and no city spawns: the Pokemon League (a_w03, code w03). Same approved v3 method as -05
(XT_city_spawns5: Lumiose habits, reachable cells only, no rooftops, alleys yes, no Pawniard/Grimer, Z-A-only partner
~5 % per spot), with: source -05s, object prefix spn_cw_, SHORT leaf names <ZONE>_ps_z<code><tile> (lead, round 28:
mounted paths <= 245), tile groups <ZONE>_ps_t<tile> (as in -05s). Static; proposal, unmounted.
Not covered here (no Paldea footprint or not a settlement): Team Star bases (camps), Zero Gate, Area Zero; Kitakami /
Blueberry settlements need a DLC ground index first (XT_round28.md section 2).
XT5_DRY=1 prints the kinds and exits.  Usage: XT_city_spawns6.py
"""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XT_city_spawns4 as C4  # noqa: E402
import XT_city_spawns5 as C5  # noqa: E402
import XT_wild_towns as XTS  # noqa: E402

SRC, OUT_NAME = 'xt-city-spawns-05s', 'xt-city-spawns-06'
TOWNS6 = {'a_w03': 'w03'}


def setup():
    XTS.TOWNS = set(XTS.TOWNS) | set(TOWNS6)
    C4.TOWNS4 = dict(TOWNS6)
    C4.CELL4.clear(); C4.CELL4.update({t: 2.0 for t in TOWNS6})
    C4.SRC = SRC
    C5.OUT_NAME = OUT_NAME
    subs = []
    for a, b, n in C4.SUBS:
        b = b.replace('xt-city-spawns-03', SRC).replace("spn_cv_", "spn_cw_")
        subs.append((a, b, n))
    subs += [("label = f'{TV.ZONE}_pokemon_spawner_z{code}{tile}'", "label = f'{TV.ZONE}_ps_z{code}{tile}'", 1),
             ("group = f'{TV.ZONE}_pokemon_spawner_t{tile}'", "group = f'{TV.ZONE}_ps_t{tile}'", 1)]
    C4.SUBS[:] = subs


def finish():
    import XT_short_names as SN
    p = C5.PRIV / OUT_NAME / f'{OUT_NAME}.json'
    m = json.loads(p.read_text())
    m.update(src='XT_city_spawns6.py', from_layer=SRC,
             note='xt-city-spawns-05s (twelve towns, short names) + Pokemon League city spawns (proposal, unmounted).')
    p.write_text(json.dumps(m, indent=0))
    SN.check(OUT_NAME)


if __name__ == '__main__':
    setup()
    if not os.environ.get('XT5_DRY'):
        assert not (C5.PRIV / OUT_NAME).exists(), OUT_NAME
    C4.pools()
    C5.pools5()
    C5.module().main()
    if not os.environ.get('XT5_DRY'):
        finish()
