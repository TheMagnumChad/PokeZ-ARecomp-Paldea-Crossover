"""Lead-only League replay controls for the W21 VC2 route."""
import argparse
from pathlib import Path
import sys
from unittest.mock import patch

import VC2_run as replay
from VC2_run import league, sl, vc
from VC_gate import SWITCH
from W6C_run import BOOT, fight, talk, talk_close

v = league.vc
KEY = 'xe_ingredient'
ROOT = sl.TEMP / 'xe'
LOCATORS = v.uu.PRIVATE / 'w12-locators-01'
ELITES = tuple(f'CROSSOVER_UU_{name}_WON' for name in ('RIKA', 'POPPY', 'LARRY', 'HASSEL'))
CASES = {
    'xe-g7': ('gate', v.BADGES[:7], (), ()),
    'xe-g8': ('gate', v.BADGES, (), ()),
    'xe-e4': ('Hassel', v.BADGES, (v.INTERVIEW_PASSED, *ELITES[:3]), (v.ELITE_CLEAR, v.ELITE_DOOR)),
    'xe-ch': ('Geeta', v.BADGES, (v.INTERVIEW_PASSED, *ELITES, v.ELITE_DOOR), (v.CHAMPION,)),
    'xe-ne': ('Nemona', v.BADGES, (v.CHAMPION,), (v.NEMONA_WON,)),
}
PURPOSE = {
    'xe-g7': 'Seven badges: interact with the gatekeeper and capture the League approach after the refused crossing.',
    'xe-g8': 'Eight badges: accept entry, capture the interview room and the first Rika question.',
    'xe-e4': 'Capture Hassel sending out his first Pokemon, the win, and the rear door offering rooftop travel.',
    'xe-ch': 'Capture Geeta battle start, win and return outside. Read back Champion rank from a private save.',
    'xe-ne': 'Capture Nemona battle start, win and Academy grounds. Read back the separate Victory Road completion flag.',
}


def plan(label):
    if label == 'xe-g8':
        frames = [9070, 9410, 9680, 10280, 12100, 12540, 13060, 13600, 14200, 14850]
        inputs = ','.join([BOOT, *talk(9160), *(f'{f}:A:10' for f in range(9700, 10260, 90)),
                           '12320:STICK_UP:100', '12580:STICK_RIGHT:28', *talk(12950),
                           *(f'{f}:A:10' for f in range(13500, 14700, 100))])
    elif label == 'xe-g7':
        frames = [9070, 9410, 9680, 10280, 10950]
        inputs = ','.join([BOOT, *talk(9160), *(f'{f}:A:10' for f in range(9700, 10400, 90))])
    else:
        frames = [9080, 9750, 10600, 12500, 14500, 15150, 16100, 16750, 17100]
        approach = ['9160:STICK_RIGHT:28', *talk(9280)] if label == 'xe-ne' else talk_close(9160)
        inputs = ','.join([BOOT, *approach, *(f'{f}:A:10' for f in range(9650, 10400, 60)),
                           *fight(10400, 15240), *(f'{f}:A:10' for f in range(15270, 15800, 90)),
                           '15820:X:10', '16020:R:10', '16220:A:10',
                           *(['16600:STICK_UP:105', '16900:A:10'] if label == 'xe-e4' else [])])
    return dict(label=label, supplied_save_seed=sl.SEED, trace_reads=True, capture_frames=frames,
                stop_frame=frames[-1] + 60, input=inputs, fail_fast_boot_s=65, stall_s=45,
                **{KEY: {'label': label}})


def save_state(data, label, *, seed=False):
    from PG_progression import saved_state

    _, badges, prereqs, wins = CASES[label]
    flags = list(dict.fromkeys([*v.BADGES, *prereqs, *wins, v.CHAMPION, v.NEMONA_WON]))
    layout, authenticate = sl.save_codec()
    save = data.parent / sl.SAVE
    raw = save.read_bytes()
    if seed:
        system = [name for name in prereqs if name in (v.INTERVIEW_PASSED, v.ELITE_DOOR, v.CHAMPION)]
        event = [name for name in prereqs if name not in system]
        raw = sl.fixture(raw, (*badges, *system), None, layout, authenticate, event_gates=event)
    if raw[-32:] != authenticate(raw[:-32]):
        raise ValueError('XE private save authentication failed')
    state = saved_state(raw, layout, dict(flags=flags, works=[], items=[]))
    expected = set(badges) | set(prereqs) | (set() if seed else set(wins))
    if {name for name, enabled in state['flags'].items() if enabled} != expected:
        raise ValueError(f'XE {label} progression mismatch: {state["flags"]}')
    if seed:
        save.write_bytes(raw)


def mount(value, data):
    from W4_area_mount import STAGING
    import za_w4_area_layer as world

    label = value['label']
    data = Path(data).resolve()
    if data != sl.QA / label / 'data' or value != plan(label)[KEY]:
        raise ValueError('XE requires a matching isolated replay')
    doc = replay.receipt()
    target = CASES[label][0]
    area = v.CHAMBER if target == 'Hassel' else v.AREA
    if target == 'gate':
        start = doc['sites']['gatekeeper']['approach_xyz'].copy()
    elif target == 'Nemona':
        start = doc['sites']['pos_event_champ_0280']['xyz'].copy()
    else:
        actor, = [row for row in doc['encounters'][area]['entries'] if row['name'] == target]
        x, y, z = actor['za_xyz']
        start = [x + 1.15, y, z]
    start[1] += .45
    route = world.route
    with patch.object(world, 'route', lambda _area, position: route(area, position)):
        world.mount({'area': v.AREA, 'travel_position': start}, data, link_readonly_assets=True)
    registry = STAGING / v.AREA / 'overlay/overlay-manifest.json'
    vc.install(data, data / v.ce.read_json(registry)['registry_file'], stage=replay.STAGE,
               mount_encounters=league.mount)
    if target != 'gate':
        locator_root = LOCATORS / 'romfs'
        if not locator_root.is_dir():
            raise FileNotFoundError(locator_root)
        home = data / 'mods' / 'xe-loc'
        home.mkdir()
        (home / 'mod.json').write_text('{"name":"XE effect locators","version":"1"}', encoding='utf-8')
        for source in locator_root.rglob('*'):
            if source.is_file():
                sl.link_base(source, home / 'romfs' / source.relative_to(locator_root))
    save_state(data, label, seed=True)
    return {'stage': league.STAGE, 'target': target}


def specs():
    ROOT.mkdir(exist_ok=True)
    paths = []
    for label, purpose in PURPOSE.items():
        replay.fresh(label)
        slot = f'paldea-unified-za-{label}'
        if (v.uu.PRIVATE / 'runs' / slot).exists():
            raise ValueError(f'Reused private slot {slot}')
        control, spec = ROOT / f'{label}.json', ROOT / f'{label}-spec.json'
        for path, doc in ((control, plan(label)), (spec, dict(
            label=slot, purpose=purpose + (' Requires private/w12-locators-01.' if CASES[label][0] != 'gate' else ''),
            cwd=sl.HERE.as_posix(), timeout_seconds=355,
            command=[Path(sys.executable).as_posix(), '-B', Path(__file__).as_posix(), '--run', control.as_posix()],
            env=dict(BX_SV_FIXTURE='1', W6T_PROFILE='stock', W6T_DOUBLES='singles', W6_TALK='tf22',
                     VP_TEST_HOST=replay.HOST_DIR, PYTHONIOENCODING='utf-8')))):
            payload = v.ce.json_bytes(doc)
            if not path.exists():
                replay.write_once(path, payload)
            elif path.read_bytes() != payload:
                raise ValueError(f'Spec changed under existing label: {path}')
        paths.extend([f'# Reviewer must see: {purpose}', spec.as_posix()])
    (sl.TEMP / 'xe-specs.txt').write_text('\n'.join(paths) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--specs', action='store_true')
    action.add_argument('--run', type=Path)
    args = parser.parse_args()
    if args.specs:
        specs()
        return 0

    import MH_module_run
    control = v.ce.read_json(args.run)
    label = control['label']
    if control != plan(label):
        raise ValueError('Unexpected XE replay control')
    with patch.object(MH_module_run, 'HOST_JOB', replay.HOST_JOB), patch.object(
        MH_module_run, 'HOST_DIR', replay.HOST_DIR
    ):
        scope = MH_module_run.runner({SWITCH: '1'})
        scope['LAYERS'][KEY] = 'XE_league'
        result = scope['main'](args.run)
    if not result and CASES[label][3]:
        save_state(sl.QA / label / 'data', label)
    return result


if __name__ == '__main__':
    sys.exit(main())
