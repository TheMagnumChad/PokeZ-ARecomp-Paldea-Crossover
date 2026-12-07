"""Prepare two fresh, hidden League replay specs on the assigned mh-67 host."""
import argparse
from pathlib import Path
import sys
from unittest.mock import patch

import VC2_league as league
import VC_run as vc
from VC_run import ce, fresh, sl, write_once

STAGE = league.vc.uu.PRIVATE / 'chatgpt/VC/w21-stock' / league.STAGE
OUT = sl.TEMP / 'vc2'
KEY = 'vc2_ingredient'
HOST_JOB, HOST_DIR = 'mh-67', 'za-mh-67'
TARGETS = {'vc2-i1': 'interview', 'vc2-n1': 'nemona'}


def receipt():
    from ST_open_preflight import check_vc

    return check_vc(STAGE)


def control(label):
    from W6C_run import BOOT, talk

    doc = receipt()
    if TARGETS[label] == 'interview':
        start = doc['sites']['gatekeeper']['approach_xyz'].copy()
        inputs = [*talk(9160), *(f'{i}:A:10' for i in range(9700, 10260, 90)),
                  '12320:STICK_UP:100', '12580:STICK_RIGHT:28', *talk(12950),
                  *(f'{i}:A:10' for i in range(13500, 14700, 100))]
        frames = [9070, 9410, 9680, 10280, 12100, 12540, 13060, 13600, 14200, 14850]
    else:
        start = doc['sites']['pos_event_champ_0280']['xyz'].copy()
        inputs = ['9160:STICK_RIGHT:28', *talk(9280), *(f'{i}:A:10' for i in range(9760, 10180, 70))]
        frames = [9070, 9460, 9860, 10150, 10570, 11050, 11640]
    start[1] += .45
    return dict(label=label, supplied_save_seed=sl.SEED, stop_frame=frames[-1] + 120,
                capture_frames=frames, input=','.join([BOOT, *inputs]), trace_reads=True,
                **{KEY: dict(label=label, area=league.vc.AREA, travel_position=start, stage=league.STAGE)})


def mount(value, data):
    from za_w4_area_layer import mount as mount_world
    from W4_area_mount import STAGING

    label = value['label']
    data = Path(data).resolve()
    if data != sl.QA / label / 'data' or value != control(label)[KEY]:
        raise ValueError('VC2 expected the matching fresh private replay')
    mount_world(value, data, link_readonly_assets=True)
    world = ce.read_json(STAGING / league.vc.AREA / 'overlay/overlay-manifest.json')
    vc.install(data, data / world['registry_file'], stage=STAGE, mount_encounters=league.mount)
    vc.seed(data, TARGETS[label])
    return {'stage': league.STAGE, 'route': TARGETS[label], 'host': HOST_DIR}


def specs():
    OUT.mkdir(exist_ok=True)
    paths = []
    for label, route in TARGETS.items():
        fresh(label)
        slot = f'paldea-unified-za-{label}'
        if (league.vc.uu.PRIVATE / 'runs' / slot).exists():
            raise ValueError(f'Used VC2 replay label: {label}')
        plan, spec = OUT / f'{label}.json', OUT / f'{label}-spec.json'
        purpose = ('Eight badges on za-mh-67. Accept the League gatekeeper prompt, reach the interview room, '
                   'then capture Rika and the first retail question.' if route == 'interview' else
                   'Champion rank on za-mh-67. Cross the Academy contact and capture Nemona’s opening singles HUD.')
        write_once(plan, ce.json_bytes(control(label)))
        write_once(spec, ce.json_bytes(dict(label=slot, purpose=purpose, cwd=sl.HERE.as_posix(),
                                           timeout_seconds=2400,
                                           command=[Path(sys.executable).as_posix(), '-B',
                                                    Path(__file__).as_posix(), '--run', plan.as_posix()],
                                           env={'BX_SV_FIXTURE': '1', 'W6T_PROFILE': 'stock',
                                                'W6T_DOUBLES': 'singles', 'W6_TALK': 'tf22',
                                                'PYTHONIOENCODING': 'utf-8'})))
        paths.append(spec.as_posix())
    write_once(sl.TEMP / 'vc2-new-specs.txt', ('\n'.join(paths) + '\n').encode())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument('--specs', action='store_true')
    action.add_argument('--run', type=Path)
    args = cli.parse_args()
    if args.specs:
        specs()
        return 0

    import MH_module_run
    from VC_gate import SWITCH

    plan = ce.read_json(args.run)
    if plan != control(plan['label']):
        raise ValueError('Unexpected VC2 QA control')
    with patch.object(MH_module_run, 'HOST_JOB', HOST_JOB), patch.object(MH_module_run, 'HOST_DIR', HOST_DIR):
        scope = MH_module_run.runner({SWITCH: '1'})
        scope['LAYERS'][KEY] = 'VC2_run'
        return scope['main'](args.run) or vc.verify(plan['label'], route=TARGETS[plan['label']])


if __name__ == '__main__':
    sys.exit(main())
