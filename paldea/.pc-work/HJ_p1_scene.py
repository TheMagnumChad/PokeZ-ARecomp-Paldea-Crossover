"""HJ P1: the picnic tableset scene, its Poco st02 fixture and the hidden test (TR-HJ-P1-2).

Data side (this file, static):
  * template  - world/ik_scene/field/picnic/hj_picnic_set_/hj_picnic_set.trscn (+_0): table, cloth, basket,
                lantern, 4 chairs, cups at SV's PicnicTablesetData.Normal offsets around (0,0,0). MH-HJ1
                (MH_hj1_picnic_plan.md) instantiates it at the player's ground-snapped pose and removes it on
                pack-up. Carriers are W4's proven SceneObject+ModelComponent (W4V_layers.carrier_objects).
  * fixture   - the same objects as an always-loaded p1_wrlv sub scene at a fixed Poco point beside the GL2
                arrival, so the props can be judged in game before MH-HJ1 exists (mode `fixed`).
Run side: `run <plan>` mounts W4T st02 (FT_light) + W12 + the HJ romfs (HJ_p1_props/HJ_p1_motions output) and,
in `fixed` mode, links the fixture from the p1_wrlv roots. `host` mode needs MH-HJ1 merged into the host
(LARECOMP_HJ_PICNIC=1) and refuses otherwise: it opens the picnic in place with the host chord, so the table
spawns at the player and the party roams. `host` also mounts the 22-carrier layer (HJ1_carriers_stage.py). No
sandwich plate is mounted (dropped by user choice, task JI).

  HJ_p1_scene.py build          write template + fixture into p1-stage/romfs and p1-stage/scene.json
  HJ_p1_scene.py check          re-read both scenes, all model paths present in p1-stage/romfs
  HJ_p1_scene.py spec           write the two controls + slot specs, list them in D:/Games/Paldea/temp/ho-ready.txt
  HJ_p1_scene.py run <plan>     lead slot only (hidden, muted, private save copy, ordinary lock)
Static commands never launch the game or take the lock. Private data stays on D:.
"""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
QA = PRIVATE / 'unified-za-qa'
STAGE = PRIVATE / 'HJ/p1-stage'
ROMFS = STAGE / 'romfs'
TABLES = PRIVATE / 'HJ/sv-tables/worlddatapicnicpicnic_systemdefault_system_data.bin.json'
READY = Path('D:/Games/Paldea/temp/ho-ready.txt')
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'

AREA, MOD, LAYER = 'p1_wrlv', 'hj-p1-picnic', 'hj_ingredient'
ARRIVAL = (2662.0, 11.27, -753.0)        # GL2's proven Poco arrival on the W4T st02 world (SV frame)
ANCHOR_XZ = (2662.0, -748.5)             # fixture table 4.5 m from the arrival
TEMPLATE = 'world/ik_scene/field/picnic/hj_picnic_set_/hj_picnic_set'
FIXTURE = 'hj_p1_set'
HOST, HOST_ENV = 'mh-08', {'LARECOMP_QA_BC_WRLD': '1'}
M = 'field_graphic/common_model/'
# role -> model; the 01/02 cup pair is read as tumbler/bottle [open: SV binds the pair per cup set].
MODELS = {
    'table': M + 'pi_tabel01/pi_tabel01.trmdl',
    'cloth': M + 'pi_tabel01/pi_tabel01_01_01.trmdl',
    'basket': M + 'pi_basket01/pi_basket01.trmdl',
    'lantern': M + 'pi_lantern01/pi_lantern01.trmdl',
    'chair': M + 'pi_chair01/pi_chair01.trmdl',
    'tumbler': M + 'pi_cup01/pi_cup01_01.trmdl',
    'bottle': M + 'pi_cup01/pi_cup01_02.trmdl',
}
LABELS = {'fixed': 'hj-p1-poco-fx-a01', 'host': 'hj-p1-poco-a01'}


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def jbytes(value):
    return (json.dumps(value, indent=2) + '\n').encode('utf-8')


def layout():
    """[(role, model, xyz, yaw_radians)] around the table origin, from PicnicTablesetData.Normal."""
    normal = json.loads(TABLES.read_bytes())['PicnicTablesetData']['value']['Normal']

    def pose(row):
        t, r = row['translate'], row['rotate']
        return (t['x'], t['y'], t['z']), math.radians(r['y'])

    rows = [('table', MODELS['table'], (0., 0., 0.), 0.), ('cloth', MODELS['cloth'], (0., 0., 0.), 0.)]
    rows.append(('basket', MODELS['basket'], *pose(normal['BucketPos'])))
    rows.append(('lantern', MODELS['lantern'], *pose(normal['LanternPos'])))
    for n in range(4):
        seat = normal[f'Player{n}']
        rows.append((f'chair{n}', MODELS['chair'], *pose(seat['ChairPos'])))
        rows.append((f'tumbler{n}', MODELS['tumbler'], *pose(seat['TumblerPos'])))
        rows.append((f'bottle{n}', MODELS['bottle'], *pose(seat['WaterBottlePos'])))
    return rows


def objects(origin, tag):
    import W4V_layers as layers
    import W6C_scene as pose
    import W6C_build as za
    out = []
    for role, model, (x, y, z), yaw in layout():
        name = f'hj{tag}_{role}'.ljust(19, '_')[:19]
        obj, = layers.carrier_objects(model, name, (origin[0] + x, origin[1] + y, origin[2] + z))
        pose.set_pose(obj, rotation=(0., yaw, 0.))
        za._new_ids(obj, name)
        out.append(obj)
    return out


def anchor():
    from W4_area_import import height_at
    x, z = ANCHOR_XZ
    h = height_at(x, z)
    require(h is not None, 'no heightfield at the HJ anchor')
    return (x, h['height'], z)


def build():
    import W4V_layers as layers
    missing = [m for m in MODELS.values() if not (ROMFS / m).is_file()]
    require(not missing, f'Run HJ_p1_props.py first; missing {missing}')
    files = {}
    body = layers.scene_bytes('hj_picnic_set', objects((0., 0., 0.), 't'))
    files[TEMPLATE + '.trscn'] = files[TEMPLATE + '_0.trscn'] = body
    where = anchor()
    plain, numbered, link = layers.resident_names(AREA, FIXTURE)
    files[plain] = files[numbered] = layers.scene_bytes(FIXTURE, objects(where, 'f'))
    rows = []
    for path, data in sorted(files.items()):
        dest = ROMFS / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        rows.append({'logical_path': path, 'size': len(data), 'sha256': sha256(data).hexdigest()})
    manifest = {'task': 'HJ', 'phase': 'P1', 'private': True, 'packaged': False, 'area': AREA,
                'fixture_anchor': where, 'fixture_link': link, 'template': TEMPLATE + '.trscn',
                'objects': len(layout()), 'files': rows}
    (STAGE / 'scene.json').write_bytes(jbytes(manifest))
    print(json.dumps({'objects': manifest['objects'], 'anchor': [round(v, 2) for v in where], 'scenes': len(rows)}))
    return manifest


def sealed():
    manifest = json.loads((STAGE / 'scene.json').read_bytes())
    for row in manifest['files']:
        data = (ROMFS / row['logical_path']).read_bytes()
        require(sha256(data).hexdigest() == row['sha256'], f'HJ scene changed: {row["logical_path"]}')
    stamp = sha256((STAGE / 'scene.json').read_bytes()).hexdigest()
    return manifest, stamp


def check():
    import W4_scene_write as sw
    manifest, stamp = sealed()
    refs = set()
    for row in manifest['files']:
        value = sw.parse((ROMFS / row['logical_path']).read_bytes())
        refs |= {m for m in MODELS.values() if m.encode() in (ROMFS / row['logical_path']).read_bytes()}
        require(len(value['objects']) == manifest['objects'], f'{row["logical_path"]}: object count')
    require(refs == set(MODELS.values()), f'scene model refs {sorted(set(MODELS.values()) - refs)}')
    missing = [m for m in MODELS.values() if not (ROMFS / m).is_file()]
    require(not missing, f'missing models {missing}')
    print(json.dumps({'ok': True, 'scenes': len(manifest['files']), 'manifest_sha256': stamp}))


# ------------------------------------------------------------------ controls
BOOT = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10'   # W4_streamed_world.BOOT
TAPS = ('9200:STICK_LEFT:6,9224:A:8,9260:A:8,9320:STICK_UP:6,9344:A:8,9380:A:8,9440:STICK_RIGHT:6,9464:A:8,'
        '9500:A:8,9560:STICK_DOWN:6,9584:A:8,9620:A:8,9720:A:10,9780:A:10,9840:A:10,9900:A:10,9960:A:10')
# MH-HJ1 picnic input: hold R, tap Minus (open picnic in place); the same input again packs up.
OPEN, PACK = '10100:R:40,10120:MINUS:10', '13900:R:40,13920:MINUS:10'
ORBIT = ','.join(f'{t}:RSTICK_LEFT:60' for t in range(10700, 13700, 400))
STOP = 15000


def inputs(mode):
    walk = '10100:STICK_UP:90' if mode == 'fixed' else OPEN
    tail = '' if mode == 'fixed' else ',' + PACK
    return ','.join([BOOT, TAPS, walk, ORBIT]) + tail


def captures(mode):
    frames = [9150, 10060, 10400, 10650] + list(range(10740, 13700, 400)) + [13650]
    return frames + ([] if mode == 'fixed' else [14100, 14500])


def control(mode, stamp):
    ingredient = {'mode': mode, 'manifest_sha256': stamp, 'travel_position': list(ARRIVAL)}
    if mode == 'host':
        import HJ1_carriers_stage as carriers
        ingredient['carriers_sha256'] = carriers.sealed()[1]
    return {'label': LABELS[mode], 'stop_frame': STOP, 'capture_frames': captures(mode), 'input': inputs(mode),
            'trace_reads': True, 'qa_save_seed': 'mh-smk-play-09', LAYER: ingredient}


def names(mode):
    short = LABELS[mode].removeprefix('hj-p1-')
    return HERE / f'HJ_{short}.json', HERE / f'HJ_{short}-spec.json'


def write_specs():
    _, stamp = sealed()
    out = []
    purpose = {
        'fixed': ('HJ P1 fixed: SV picnic tableset (pi_tabel01, cloth, basket, lantern, 4 chairs, cups) as a fixed '
                  'p1_wrlv sub scene 4.5 m from the Poco arrival on W4T st02. Arrive, page tutorials, walk up, orbit '
                  'the camera. Pass: every prop drawn with its SV textures and native Z-A shading (no magenta, no '
                  'missing parts, no floating/sunk legs), no crash to the stop frame. Hidden, muted, private save.'),
        'host': ('HJ P1 host (TR-HJ-P1-2): MH-HJ1 opens the picnic in place at Poco with hold R + press Minus. Pass: '
                 'the tableset spawns ground-snapped at the player, the whole party spawns and roams inside the '
                 'picnic radius using Z-A companion AI and SV picnic motions, the camera orbit shows table and '
                 'party; the chord packs up and restores the field; no crash. Needs MH-HJ1 merged. Hidden, muted, '
                 'private save.'),
    }
    for mode in ('fixed', 'host'):
        label = LABELS[mode]
        require(not (QA / label).exists(), f'{label} already used')
        plan, spec = names(mode)
        plan.write_bytes(jbytes(control(mode, stamp)))
        env = {'PYTHONIOENCODING': 'utf-8', 'FT_BC': 'on', 'W4T_IDX': 'keep', 'LARECOMP_QA_WALL_S': '1500'}
        if mode == 'host':
            env['LARECOMP_HJ_PICNIC'] = '1'
            env['HJ_MH_HOST'] = 'mh-23'
        spec.write_bytes(jbytes({'label': f'paldea-unified-za-{label}', 'purpose': purpose[mode],
                                 'cwd': HERE.as_posix(), 'timeout_seconds': 2400,
                                 'command': [PY, '-B', (HERE / 'HJ_p1_scene.py').as_posix(), 'run', plan.as_posix()],
                                 'env': env}))
        out.append(spec.as_posix())
    READY.write_text(
        'HO picnic P1, lead slot (hidden, muted, private save copy, ordinary lock):\n'
        f'1. {out[0]}  [fixed tableset at Poco; runnable once p1_wrlv W4T st02 is staged]\n'
        f'2. {out[1]}  [BLOCKED: needs MH-HJ1 merged, see .pc-work/MH_hj1_picnic_plan.md]\n', encoding='ascii')
    print(json.dumps({'specs': out, 'ready': str(READY)}))


# ------------------------------------------------------------------ mount / run
def mount(value, data):
    import FT_light
    import W9X_titan as w9x
    import W4_scene_write as sw
    from CH_services import world_roots
    from W17_w12_02 import mount_w12

    manifest, stamp = sealed()
    data = Path(data).resolve(strict=True)
    mode = value['mode']
    require(data == (QA / LABELS[mode] / 'data').resolve(), 'HJ mounts only its own private QA copy')
    require(value['manifest_sha256'] == stamp and value['travel_position'] == list(ARRIVAL), 'HJ control is stale')
    require(FT_light.enabled(AREA), 'This replay needs FT_BC=on')
    world = FT_light.mount({'area': AREA, 'travel_position': list(ARRIVAL)}, data, link_readonly_assets=True)
    models = mount_w12(data)
    fixture = {row['logical_path'] for row in manifest['files'] if f'/{FIXTURE}_/' in row['logical_path']}
    written = 0
    for path in sorted(ROMFS.rglob('*')):
        if not path.is_file():
            continue
        logical = path.relative_to(ROMFS).as_posix()
        if mode == 'host' and logical in fixture:
            continue
        require(not w9x.present(data, logical), f'Two layers provide {logical}')
        target = data / 'mods' / MOD / 'romfs' / logical
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(path, target)
        written += 1
    if mode == 'fixed':
        _, roots = world_roots(AREA)
        for name in roots:
            target = data / name
            value_ = sw.parse(target.read_bytes())
            require(manifest['fixture_link'] not in value_['deps'], 'p1_wrlv already links the HJ fixture')
            value_['objects'].append(sw.subscene(manifest['fixture_link']))
            value_['deps'].append(manifest['fixture_link'])
            body = sw.write(value_)
            require(sw.parse(body) == value_, 'HJ root patch round trip failed')
            w9x.private_write(target, body)
    layer = None
    if mode == 'host':
        import HJ1_carriers_stage as carriers
        require(value['carriers_sha256'] == carriers.sealed()[1], 'HJ carrier control is stale')
        layer = carriers.mount(data)
    return {'mode': f'hj-p1-{mode}', 'w4': world, 'w12': models, 'hj_files': written, 'carriers': layer}


def host():
    import MH_module_run as mh
    mh.HOST_JOB, mh.HOST_DIR = HOST, f'za-{HOST}'
    return mh


def run(path):
    plan = json.loads(path.read_bytes())
    mode = plan[LAYER]['mode']
    require(plan == control(mode, sealed()[1]) and not (QA / plan['label']).exists(), 'Unexpected or used HJ control')
    if mode == 'host':
        require(os.environ.get('LARECOMP_HJ_PICNIC') == '1' and os.environ.get('HJ_MH_HOST'),
                'MH-HJ1 is not merged: set HJ_MH_HOST to the host job that carries it (MH_hj1_picnic_plan.md)')
        global HOST
        HOST = os.environ['HJ_MH_HOST']
    scope = host().runner(HOST_ENV)
    scope['LAYERS'][LAYER] = 'HJ_p1_scene'
    return scope['main'](path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('build', 'check', 'spec', 'run'))
    ap.add_argument('plan', nargs='?')
    a = ap.parse_args()
    if a.cmd == 'build':
        build()
    elif a.cmd == 'check':
        check()
    elif a.cmd == 'spec':
        write_specs()
    else:
        return run(Path(a.plan))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
