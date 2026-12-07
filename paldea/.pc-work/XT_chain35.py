"""XT round 35: twin of the queued xt-wild-paldea-04h-prep (VT9_wild04_split.prepare) with the r35 named-location
polygons (XT_loc_prims: the 5 primitive-collider locations, loc_desert_east/west, loc_lake_south/east,
loc_snowymountain_01, that the round-29 reader skipped: Cacnea, Cacturne, Hippopotas, Sandile and 7 more rows).
Same outputs as 04h-prep (w5/ao-spawn-96-violet-compass, w5/wrlv-04-violet-compass-pw), so 04h-build and the rest of
the round-34 chain run unchanged after it.
  prep       slot job body (builds r35-paldea-locations.json from the player's Violet first if missing)
  slotspec   D:/Games/Paldea/temp/xt/slot/XT_wild-04h-prep2-spec.json
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PY = sys.executable


def prep():
    import VT9_wild04_split as V9
    import XT_loc_prims as LP
    if not LP.R35.exists():
        LP.build()
    V9.need_gifts()
    for p in ('w5/ao-spawn-96-violet-compass', 'w5/wrlv-04-violet-compass-pw', 'xt-wild-paldea-04'):
        assert not (V9.PRIV / p).exists(), f'{p} exists'
    m = V9.module('prepare')
    assert m.POLY.name == 'r29-paldea-locations.json', m.POLY
    m.POLY = LP.R35                                   # polygons() / locations() read this global
    assert len(m.polygons()) == 110, 'expected 105 mesh + 5 primitive locations'
    m.rebuild()
    print('prep done with', LP.R35.name)


def slotspec():
    p = Path('D:/Games/Paldea/temp/xt/slot/XT_wild-04h-prep2-spec.json')
    assert not p.exists(), p
    p.write_text(json.dumps({'label': 'xt-wild-paldea-04h-prep2',
        'purpose': 'XT round 35 twin of xt-wild-paldea-04h-prep (static, no game launch; run after vt7-bj-allver-01, before '
                   'xt-wild-paldea-04h-build): identical (AO Compass stage ao-spawn-96 + HX merge with the all-versions gifts '
                   '-> w5/wrlv-04-violet-compass-pw) except the named-location polygons: r35 adds the 5 SV locations with '
                   'primitive colliders (both Asado desert halves, two lakes, a snow mountain), so Cacnea, Cacturne, '
                   'Hippopotas, Hippowdon, Sandile, Krokorok, Cryogonal, Crabominable, Bergmite, Avalugg and a lake Gyarados '
                   'row spawn (were withheld as location_unresolved). Same output labels. New folders only.',
        'cwd': HERE.as_posix(), 'timeout_seconds': 3600,
        'command': [PY.replace('\\', '/'), '-B', 'XT_chain35.py', 'prep'], 'env': {'PYTHONIOENCODING': 'utf-8'}}, indent=1))
    print(p)


if __name__ == '__main__':
    {'prep': prep, 'slotspec': slotspec}[sys.argv[1]]()
