"""Mount the DS revision on copied W4 roots. Only --run starts the lead's replay."""

import json
import os
from pathlib import Path
import sys

import CL_raids as cl
import W4_scene_write as scene
import W6C_build as w6
import W9_boss_build as boss
from CH_services import world_roots
from DS_dlc_bosses import NAMES, move_stage


HERE = Path(__file__).resolve().parent
LABEL = 'ds-k1-oki-a01'
PLAN = HERE / (LABEL + '.json')
AREA = 'p1_dk1v'


def linked_root(body, area):
    label = area + '_ds_boss'
    tree = scene.parse(body)
    for target in (label, area + '_zone'):
        link = f'../{area}/sub_scene/{target}_/{target}.trscn'
        if link in tree['deps']:
            if target == label:
                raise ValueError('DS already linked in this field root')
            continue
        tree['objects'].append(scene.subscene(link))
        tree['deps'].append(link)
    patched = scene.write(tree)
    if scene.parse(patched) != tree:
        raise ValueError('DS field link failed readback')
    return patched


def read_stage(name, pin=None):
    if name not in NAMES.values():
        raise ValueError('Unknown DS revision')
    base = boss.STAGING / name / 'overlay'
    meta, files, digest = cl.overlay(base)
    if (meta['mod'] != name or meta['source_edition'] != boss.SOURCE.edition or
            meta['sv_identity'] != boss.SOURCE.identity() or (pin and digest != pin)):
        raise ValueError('DS revision or selected SV source changed')
    for logical, row in files.items():
        if row['relative_file'] != f'mods/{name}/romfs/{logical}' or '..' in Path(logical).parts:
            raise ValueError('Invalid DS member path')
        cl.checked(base / row['relative_file'], row)
    return base, meta, digest


def inputs(name, meta, data):
    from CU_starmobile import compose_personal
    from DI_form_slots import mount as mount_forms, planned
    from W17_w12_02 import checked_manifest, mount_w12

    moves_root = move_stage(meta['moves03b_sha256'])
    report, moves, digest = cl.overlay(moves_root)
    if digest != meta['moves03b_sha256'] or report['source_edition'] != meta['source_edition']:
        raise ValueError('Moves-03b inputs changed')
    if name == NAMES['probe']:
        if checked_manifest()[1] != meta['w12_02'] or meta['pending_plain_cfgs']:
            raise ValueError('Okidogi requires the sealed W12-02 model')
        mount_w12(data)
        from W5D_native import mount_w16
        mount_w16(data)
    else:
        forms = planned(meta['sv_identity'])
        root, entries, _ = forms.sealed()
        for path, expected in meta['pending_plain_cfgs'].items():
            member = 'romfs/' + path
            body = cl.checked(root / member, entries[member])
            if cl.digest(body) != expected:
                raise ValueError(f'W12 model cfg differs from staged DS cfg: {path}')
        mount_forms(data, meta['w12_03b'])
    personal = 'avalon/data/personal_array.bin'
    target = data / 'mods/w12-sv-pokemon/romfs' / personal
    if target.stat().st_nlink != 1:
        raise ValueError('DS needs a private personal table copy')
    for logical, row in moves.items():
        source = moves_root / row['relative_file']
        raw = cl.checked(source, row)
        if logical == personal:
            original = target.read_bytes()
            if name == NAMES['probe']:
                if cl.digest(original) != report['w12_personal_sha256']:
                    raise ValueError('Okidogi W12 personal base changed')
                target.write_bytes(raw)
            else:
                target.write_bytes(compose_personal(original, report, moves_root=moves_root))
        else:
            dest = data / row['relative_file']
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, dest)


def mount_overlay(name, data, pin=None):
    data = Path(data).resolve(strict=True)
    if data.drive.lower() != 'd:' or not data.is_relative_to(cl.PRIVATE) or data.name != 'data':
        raise ValueError('Expected a private D: data directory')
    base, meta, digest = read_stage(name, pin)
    if (data / 'mods' / name).exists():
        raise ValueError('DS revision is already mounted')
    if not (data / 'mods').exists():
        # Ordinary W9 ingredient entry, without a separately mounted world. The
        # focused replay and first entry into the full revision both start in Kitakami.
        from za_w4_area_layer import mount as mount_world
        mount_world({'area': AREA, 'travel_position': arrival(meta)}, data, link_readonly_assets=True)
    patches = {}
    for area in meta['areas']:
        roots = list((data / 'mods').glob(f'*/romfs/{w6.SCN}/{area}_/{area}.trscn'))
        if not roots:
            continue
        overlay, members = world_roots(area)
        if len(roots) != 1 or len(members) != 2:
            raise ValueError(f'Ambiguous or missing W4 field roots for {area}')
        for rel, row in members.items():
            target = data / rel
            if target.stat().st_nlink != 1 or target.samefile(overlay / rel):
                raise ValueError('DS must link a copied field scene')
            patches[target] = linked_root(cl.checked(target, row), area)
    if not patches:
        raise ValueError('Mount a matching W4 area before the DS revision')
    inputs(name, meta, data)
    for row in meta['files']:
        rel = row['relative_file']
        dest = data / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.link(base / rel, dest)
    for target, raw in patches.items():
        target.write_bytes(raw)
    return {'mode': 'w9', 'value': name, 'files': len(meta['files']), 'scene_roots': len(patches),
            'manifest_sha256': digest}


def arrival(meta):
    from CV_raid_data import grounded
    item, = [e for e in meta['encounters'] if e['key'] == 'kitakami_okidogi']
    if item['site']['area'] != AREA:
        raise ValueError('Expected the Kitakami Okidogi encounter')
    x, y, z = item['actor_xyz']
    return grounded('kitakami', (x + 1, y, z), lift=1.5)


def mount(value, data):
    from za_w4_area_layer import mount as mount_world
    if Path(data).resolve(strict=True) != cl.PRIVATE / 'unified-za-qa' / LABEL / 'data':
        raise ValueError('Unexpected Okidogi QA root')
    _, meta, _ = read_stage(NAMES['probe'], value['manifest_sha256'])
    world = mount_world({'area': AREA, 'travel_position': arrival(meta)}, data, link_readonly_assets=True)
    return {'world': world, **mount_overlay(NAMES['probe'], data, value['manifest_sha256'])}


def probe_plan():
    from W6C_run import BOOT, SEED, talk_close
    from W9_fight_input import catch_block, story_fight_block
    _, meta, digest = read_stage(NAMES['probe'])
    arrival(meta)
    combat, _, _ = story_fight_block(10400, 10)
    catch, _, _ = catch_block(14400)
    keys = [BOOT, *talk_close(9200), *(f'{f}:A:10' for f in range(9760, 10350, 75)),
            *combat, *catch, *(f'{f}:A:10' for f in range(14860, 15320, 90)), *talk_close(15500)]
    return {'label': LABEL, 'stop_frame': 16200, 'capture_frames': [
        4220, 8900, 9250, 9370, 9490, 9610, 9890, 10350, 10800, 11500, 12500, 13500,
        14350, 14520, 14720, 15100, 15700, 16100], 'input': ','.join(keys),
        'supplied_save_seed': SEED, 'trace_reads': True, 'ds_dlc_ingredient': {'manifest_sha256': digest}}


def spec():
    from W6C_run import PY
    from W4_area_mount import STAGING
    plan = probe_plan()
    if (cl.PRIVATE / 'unified-za-qa' / LABEL).exists() or (cl.PRIVATE / 'runs' / ('paldea-' + LABEL)).exists():
        raise ValueError('Okidogi replay label already used')
    PLAN.write_text(json.dumps(plan, indent=2) + '\n', encoding='utf-8')
    purpose = ('After the W4D2 Kitakami stack verify succeeds, approach the Okidogi attendant, interact and '
               'check for the native Rogue arena, the matching model and bousou cfg, boss HP and damage. '
               'After victory check field return, attendant removal, fixed Okidogi appearance, '
               'the ball attempt, capture or failure, and repeat interaction. '
               'Review trace and frames separately for each outcome.')
    job = {'label': 'paldea-' + LABEL, 'purpose': purpose, 'cwd': HERE.as_posix(), 'timeout_seconds': 2400,
           'command': [PY, '-B', (HERE / 'DS_dlc_run.py').as_posix(), '--run', PLAN.as_posix()],
           'required_manifest_path': (STAGING / AREA / 'overlay/overlay-manifest.json').as_posix(),
           'env': {'PYTHONIOENCODING': 'utf-8'}}
    PLAN.with_name(LABEL + '-spec.json').write_text(json.dumps(job, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    if sys.argv[1:] == ['--spec']:
        spec()
    elif len(sys.argv) == 3 and sys.argv[1] == '--run' and Path(sys.argv[2]).resolve() == PLAN:
        from W4D2_dlc_parity import verify
        import run_unified_za_qa as qa
        if json.loads(PLAN.read_bytes()) != probe_plan():
            raise ValueError('Okidogi control changed')
        verify('p1_dk1b')
        qa.LAYERS['ds_dlc_ingredient'] = 'DS_dlc_run'
        raise SystemExit(qa.main(PLAN))
    else:
        raise SystemExit('Expected --spec or --run <pinned plan>')
