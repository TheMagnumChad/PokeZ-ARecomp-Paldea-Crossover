"""HY world layer `hyc` (II, 2026-12-01): HY's Cortondo olive course part linked into p1_wrld as a new W4V layer.

HY_stage.py stages the course part (world objects with Z-A collision) under private HY/r1/stage and says its block
link into p1_wrld is not mounted. This layer mounts it the W4Town way, as its own W4V layer (p1_wrld -> p1_wrlv):
  * part   the staged HY files, byte for byte (checked against HY's manifest.json and FO_refcheck first)
  * block  area/p1_wrld/sub_scene/p1_nbhycs_  W4Town.block_scene(stock, 'hyc', 's', box, literal): an always-loaded
           ConditionalStreamingGroup whose box is HY's area box (invisible-wall volume + 5 m) grown by SV's s band
           load radius (220 m; block_scene adds SV's 55 m unload hysteresis), the W4Town band rule
  * root   one root link to the block (composed into p1_wrlv by W4V_layers.compose); nothing replaced
The sealed p1_wrld and every other layer are only read. W4V_layers.LAYERS lists 'hyc' (compose it after town).

  HY_layer.py --check            in memory: HY stage check, block round trip, Z-A path overlap (no writes)
  HY_layer.py --build p1_wrld    stage the layer into STAGING/p1_wrld/w4v/hyc (W4V_layers.stage calls this)
Compose (lead slot job, the town route): W4V_layers.py --stage-apply p1_wrld <current layers>,hyc
No game, no compiler, no lock. Game data stays on private D:.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

AREA, LAYER, CODE, BAND = 'p1_wrld', 'hyc', 'hyc', 's'
REVISION = 1


def require(ok, msg):
    if not ok:
        raise SystemExit(msg)


def sha(b):
    return sha256(b).hexdigest()


def layer_files():
    import HY_stage as HYS
    import W4Town_towns as T
    import W4V_layers as L
    checked = HYS.check_stage()                                  # staged bytes == manifest, FO_refcheck verdict
    manifest_bytes = (HYS.STAGE / 'manifest.json').read_bytes()
    m = json.loads(manifest_bytes)
    mount = m['stats']['mount']
    logical, numbered, literal = L.part_names(AREA, HYS.STEM)
    require(mount['part_scene'] == logical and mount['block_literal'] == literal and mount['band'] == BAND,
            f'HY mount fields changed: {mount}')
    files = {r['path']: (HYS.STAGE / 'romfs' / r['path']).read_bytes() for r in m['files']}
    require(logical in files and numbered in files, 'HY part scene missing from the stage')
    (cx, cz), half = mount['area_centre_xz'], mount['area_half_xz']
    load = T.RADIUS[BAND][0]
    box = ((cx, cz), (half[0] + load, half[1] + load))
    block_logical, block_numbered, link = T.block_names(CODE, BAND)
    data = T.block_scene(L.stock(), CODE, BAND, box, literal)
    require(not (set(files) & {block_logical, block_numbered}), 'HY stage already serves the block path')
    files[block_logical] = files[block_numbered] = data
    from W4_area_import import za_overlap
    overlap = za_overlap(list(files))
    require(not overlap, f'hyc paths overlap the Z-A catalogue: {overlap[:5]}')
    plan = {'revision': REVISION, 'source': 'HY_stage.py (HY/r1/stage)', 'hy_manifest_sha256': sha(manifest_bytes),
            'hy_check': checked, 'part_scene': logical, 'block_scene': block_logical, 'root_links': [link],
            'replaces': [], 'box': {'centre_xz': [cx, cz], 'hy_half_xz': half, 'load_half_xz': list(box[1]),
                                     'unload_pad': T.RADIUS[BAND][1] - load, 'band': BAND},
            'block_sha256': sha(data)}
    return files, plan


def check():
    files, plan = layer_files()
    import W4_scene_write as sw
    scene = sw.parse(files[plan['block_scene']])
    group = scene['objects'][0]
    require(group['type'] == 'trinity_ConditionalStreamingGroup' and
            group['children'][0]['type'] == 'trinity_ConditionalStreamingArea', 'block scene shape')
    require(scene['deps'] == ['../../../../unity_output/p1_nhycs_/p1_nhycs.trscn'], f'block links {scene["deps"]}')
    return {'check': 'ok', 'files': len(files), 'mib': round(sum(map(len, files.values())) / 2 ** 20, 2),
            'root_links': plan['root_links'], 'block': plan['block_scene'], 'box': plan['box'],
            'hy_refcheck': plan['hy_check']['refcheck']}


def build(area):
    require(area == AREA, 'hyc: Paldea p1_wrld only')
    import W4V_layers as L
    files, plan = layer_files()
    out = L.write_layer(AREA, LAYER, files, plan)
    return {'layer': LAYER, **out, 'root_links': plan['root_links'], 'block_sha256': plan['block_sha256']}


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--check']:
        print(json.dumps(check(), default=str))
    elif a[:1] == ['--build'] and len(a) == 2:
        print(json.dumps(build(a[1]), default=str))
    else:
        raise SystemExit(__doc__)
