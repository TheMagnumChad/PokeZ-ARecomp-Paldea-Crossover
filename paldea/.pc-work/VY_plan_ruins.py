"""VY: vy76-plan-ruins-route. SV's plan_ter_<tile>_streaming_<s|m> cells (objects_un_plan_ruin01_* arches, walls,
pillars) are linked UNCONDITIONALLY from SV's streaming_field_s/m GridStremingGroups, exactly like the ordinary ter_
cells (same SubScene payload, no condition field; 103 plan cells Paldea-wide) and hold only static Model/Collision/
ModelInstancer roots: present from the start of the game. W4's tile converter reads only ter_* cells, so none is in the
port. Built like vy71's open-world variant: W4_area_scene.build (part=True, terrain off) with the route plan cells as
place donors, W4_PLACE_COL=za (their collision converts as W4's place collision), part p1_vwrpl01 linked from bk0303.
Usage: VY_plan_ruins.py --check | --build OUT    (VY_TILES=all: every plan cell in Paldea)
"""
import hashlib, json, os, sys
from pathlib import Path
os.environ.setdefault('W4_SRT_VERSION', '2'); os.environ.setdefault('W4_ANIM_COMPANIONS', '1'); os.environ.setdefault('W4_PLACE_COL', 'za')

STEM, BK = 'p1_vwrpl01', '0303'
ROUTE = ('04_01', '05_01', '04_02', '05_02', '04_03', '05_03')
UO = 'world/scene/parts/field/unity_output'


def cells():
    import W4V_layers as L
    tiles = L.region('p1_wrld')['tiles'] if os.environ.get('VY_TILES') == 'all' else ROUTE
    ps = [f'{UO}/plan_ter_{t}_streaming_{b}_/plan_ter_{t}_streaming_{b}_0.trscn' for t in tiles for b in ('xs', 's', 'm', 'l')]
    got = {}
    for i in range(0, len(ps), 60):
        got.update(L.violet(ps[i:i + 60]))
    return [p for p in ps if got.get(p) is not None and len(bytes(got[p])) > 200]


def build(write_to=None):
    import W4_area_scene as A, W4V_layers as L
    import VY_bk_part as BP
    paths = cells()
    built = A.build(['04_02'], area='p1_plan', scenes=tuple(paths), part=True, sky=False, terrain=False)
    files = dict(built['render_files'])
    logical, numbered, _ = L.part_names('p1_wrld', STEM)
    bkfiles = BP.part(STEM, [], BK)                  # bk0303 + link (empty placeholder part replaced below)
    bkfiles.update({logical: built['scene'], numbered: built['scene']})
    files.update(bkfiles)
    rep = {'cells': [p.split('/')[-2].rstrip('_') for p in paths], 'place_roots': built['place_roots'], 'files': len(files),
           'mb': round(sum(map(len, files.values())) / 2 ** 20, 1)}
    if write_to:
        BP.write(write_to, files, 'VY_plan_ruins.py', rep)
    return rep


if __name__ == '__main__':
    print(build(sys.argv[2] if sys.argv[1] == '--build' else None))
