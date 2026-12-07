"""W4 (Claude-2): town-stall bisect on town_t08 (tile 05_08), needed before towns join the streamed world.

Both collider fixes still stall on the loading tip (lead: st08 swap f7900; zt08-a02 za f7900, 2026-11-30).
st08's last reads were t08 house textures; zt08-a02's last place reads were objects_un_lantern01 textures
(an animated lantern, .tracn) and plants_me_tree_fir01_snow lod1. Streamed towns will hit the same stall,
so this bisect runs before towns join p1_wrld. Same tile, same start (tile centre, terrain-supported),
same orbit control as w4-zt08-a01; place colliders in the za mode (detached, Z-A world blocks):

  p1_b008  control: tile 05_08 terrain + ground + plants, no places    (must reach field like reg1)
  p1_bn08  places without any house root  (W4_PLACE_DROP=objects_un_t08house)
  p1_bh08  exactly one house root and nothing else (W4_PLACE_ONLY=objects_un_t08house01, MAX=1)
  p1_ba08  all places, AnimationComponents pruned (W4_PLACE_MODE=noanim: lantern etc. static)

Reading: control fails -> the stall is the tile/arrival, not the town. bn08 passes and bh08 fails ->
house models/materials (BGLayerDepthFade etc., AL item 4). ba08 passes -> animation path (AL item 2).

usage: W4_town_bisect.py --stage   HEAVY D: writes (~4 x 30-70 MB): slot job unified-za-w4-tb08-st01 only
       W4_town_bisect.py --dry     prints the variants and env, no writes
No game, no lock, no saves.
"""
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from W4_area_import import STAGING

TILE, TOWN = '05_08', 'town_t08'
VARIANTS = [  # (area, run label, purpose, env, with places)
    ('p1_b008', 'w4-tb08-ctl-a01', 'Town bisect control: tile 05_08 terrain+ground+plants, no town', {}, False),
    ('p1_bn08', 'w4-tb08-nohs-a01', 'Town bisect: tt08 places without house roots (za colliders)',
     {'W4_PLACE_DROP': 'objects_un_t08house'}, True),
    ('p1_bh08', 'w4-tb08-hs1-a01', 'Town bisect: exactly one t08 house root, nothing else of the town (za colliders)',
     {'W4_PLACE_ONLY': 'objects_un_t08house01', 'W4_PLACE_ONLY_MAX': '1'}, True),
    ('p1_ba08', 'w4-tb08-noan-a01', 'Town bisect: all tt08 places, AnimationComponents pruned (za colliders)',
     {'W4_PLACE_MODE': 'noanim'}, True),
]


def stage():
    from W4_regions import run_watched
    from W4_lead_specs import write
    summary, runs = {}, []
    for area, label, purpose, extra, places in VARIANTS:
        env = dict(os.environ, **extra)
        args = ['W4_area_scene.py', '--tiles', TILE, '--area', area, '--visible', '--plants']
        if places:
            env.update(W4_PLACE_COL='za', W4_ANIM_COMPANIONS='1')
            args += ['--places', TOWN]
        try:
            out, peak = run_watched(args, env)
        except SystemExit as error:
            summary[area] = {'error': str(error)[-600:]}
            print(area, 'FAILED', flush=True)
            continue
        report = json.loads(out)
        summary[area] = {k: report.get(k) for k in ('colliders', 'scene_bytes', 'render_files', 'place_roots',
                                                    'place_filter', 'plant_roots', 'start_position')}
        summary[area]['peak_gb'] = peak
        if places and not report.get('place_roots'):
            summary[area]['warning'] = 'filter kept no place roots'
        runs.append((label, purpose, area, 'orbit', 600))
        print(area, json.dumps(summary[area]), flush=True)
    summary['run_specs'] = write(None, runs)
    (STAGING / 'tb08-summary.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    if sys.argv[1:] == ['--stage']:
        stage()
    elif sys.argv[1:] == ['--dry']:
        for v in VARIANTS:
            print(v[0], v[1], v[3], 'places' if v[4] else 'no places')
    else:
        raise SystemExit(__doc__)
