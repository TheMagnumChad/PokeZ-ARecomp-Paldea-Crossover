"""W4 (Claude-2): stage the two DLC grids as their own areas, with towns and buildings (static job, run in the lead's slot).

Violet 4.0.0 has two more 4x4 terrain grids besides Paldea's 10x10, each in its own frame
(x 0..2000, z 0..-2000, 500-unit tiles, 513x513 heightmaps; read with W4_area_import.read_tile):
  tiles 10_00..13_03 -> area p1_dlc1 = Kitakami  (Violet field_1; confirmed by ChatGPT AI/AQ)
  tiles 20_00..23_03 -> area p1_dlc2 = Blueberry (Violet field_2, the Terarium; confirmed by ChatGPT AI/AQ)
(Correction: an earlier note called 20_03/21_03 "Kitakami tiles"; they are two tiles of the Blueberry grid.)

Outdoor geometry (ChatGPT AQ): each field's outdoor root streams through `unity_output_1` (Kitakami:
52 scenes, 800 static roots incl. Mossui Town, Kitakami Hall, Loyalty Plaza) or `unity_output_2`
(Blueberry: 63 scenes, 698 roots incl. the four biomes, Central Plaza, both caves, the dome). The
donor list is `fields[field].place_donor_scene_paths` in the private AQ manifest; each scene goes
through W4_city.static_roots (authored world SRTs kept) and its closure admits both numbered
unity_output namespaces (W4_city.SEED_PREFIXES). Rooms are separate (AQ `rooms[area_id]`), not staged here.

Collision: the DLC place colliders are legacy Violet `hknpCompressedMeshShape` like the Paldea towns
(the town-stall suspect, ChatGPT AL), so place collision is converted to Z-A blocks
(W4_PLACE_COL=swap or za, W4_collider_convert) and animation companions are staged (W4_ANIM_COMPANIONS=1).
Switches: --col swap (default: components untouched, original collider paths serve Z-A blocks)
or --col za (detach, world-space Z-A blocks); W4_DLC_PLACES=0 stages terrain only (previous behaviour).

Steps: stage terrain colliders per tile (threshold 1.0, skipped when already staged), build each area
with LOD-4 ground, plants, sky and the AQ donors (W4_area_scene), rebuild the combined registry, then
write the lead's run spec unified-za-w4-dlcN-a01 from the staged start (W4_lead_specs).
Heavy disk writes: run it through the slot runner so it does not overlap a native job.
No game, no lock, no saves.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from W4_area_import import STAGING

GRIDS = {'p1_dlc1': '1', 'p1_dlc2': '2'}
FIELDS = {'p1_dlc1': 'field_1', 'p1_dlc2': 'field_2'}      # AQ manifest keys
RUN_LABELS = {'p1_dlc1': 'w4-dlc1-a01', 'p1_dlc2': 'w4-dlc2-a01'}
FIRST = {'p1_dlc1': '11_01', 'p1_dlc2': '21_01'}   # an inner tile first: the arrival is the first tile's centre


def tiles(prefix):
    return [f'{prefix}{x}_{y:02}' for x in range(4) for y in range(4)]


def run(args, env=None):
    proc = subprocess.run([sys.executable, '-B', *args], cwd=HERE, env=env, capture_output=True, text=True)
    if proc.returncode:
        raise SystemExit(f'{args[0]} failed:\n{proc.stderr[-3000:]}')
    return proc.stdout


def main():
    report = {}
    args_in = sys.argv[1:]
    col = 'swap'
    if '--col' in args_in:
        at = args_in.index('--col')
        col = args_in[at + 1]
        del args_in[at:at + 2]
    if col not in ('swap', 'za'):
        raise SystemExit('--col must be swap or za')
    wanted = args_in or list(GRIDS)
    places = os.environ.get('W4_DLC_PLACES', '1') != '0'
    for area, prefix in GRIDS.items():
        if area not in wanted:
            continue
        grid = tiles(prefix)
        for tile in grid:
            if not (STAGING / f'p1_t{tile}' / 'manifest.json').exists():
                run(['W4_area_import.py', '--tile', tile, '--stage', '--threshold', '1.0'])
        order = [FIRST[area]] + [t for t in grid if t != FIRST[area]]
        env = dict(os.environ, W4_VISIBLE_LOD='4')
        args = ['W4_area_scene.py', '--tiles', ','.join(order), '--area', area, '--visible', '--plants']
        if places:
            env['W4_PLACE_COL'] = col
            env.setdefault('W4_ANIM_COMPANIONS', '1')
            args += ['--aq-field', FIELDS[area]]
        out = json.loads(run(args, env))
        report[area] = {k: out.get(k) for k in ('scene_bytes', 'colliders', 'visible_sub_meshes', 'plant_roots',
                                                'place_roots', 'donor_scenes', 'place_collision_mode',
                                                'place_collision', 'render_files', 'start_position')}
        print(area, report[area], flush=True)
    report['registry'] = json.loads(run(['W4_registry_all.py']))['rows']
    if places:
        from W4_lead_specs import write
        report['lead_specs'] = write([RUN_LABELS[a] for a in wanted if a in RUN_LABELS])
    (STAGING / f"dlc-summary-{'-'.join(wanted)}.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
