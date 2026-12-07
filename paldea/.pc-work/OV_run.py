"""OV runner (2026-12-02, static-written, NOT run): one SV restaurant meal on the merged host za-mh-36 (ov-eat on).

KR_run shape (MH19_run -> MH_module_run), pointed at mh-36. The plan carries one `ov_host` block:
    "ov_host": {"module": "ov-eat", "env": {"LARECOMP_OV_EAT": "1", "LARECOMP_MP_MEAL": "qa", "LARECOMP_MP_HUD": "write"},
                "log_prefix": "[ov]"}
`dy_ingredient` is mounted by OV_layer (HM_shops2's shops-02 mount + the ov-eat-01 trigger table), so OV_RUN_PLAN must
point at the plan file (the spec env sets it). Needs the mh-36 build and smoke, the six FEVT_OV_EAT_* rows in the production
system_flag.bin (W7 owner), and a gq-city-st/gq-gate/gq-ci pass first (HM_shops2.md "Lead replay").

usage: OV_run.py <plan.json>          lead slot
       OV_run.py --check <plan.json>  static: plan rules, label, layers, host (if built). No game.
       OV_run.py plan                 write OV_ov-eat-a01.json + OV_ov-eat-a01-spec.json (arrival from the HM point)
"""
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import OV_w7_table as w7  # noqa: E402

LABEL = 'ov-eat-a01'
HOST = 'mh-36'
POINT = 'hm_shop_04'                 # Seabreeze Cafe (restaurant 09), p1_msc1; dish 0 = meal index 15, price 1450
PYTHON = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
PURPOSE = ('DEPENDS ON mh-36 built and smoked with the pinned w7-ov-eat-01 table (1964 rows). '
           'After gq-city-st, gq-gate, gq-ci: '
           'arrive in p1_msc1 at Seabreeze Cafe (restaurant 09, hm_shop_04), press A (open), A (greeting), A (dish 0 = meal 15, '
           '1450), B. Pass: [ov] installed 1 mode=1; [ov] baseline go=0; [ov] eat meal=15 shop=3 dish=0 apply=1 ok=1; [mp] activate '
           'meal=15 ok=1 ... ms=1800000; [mp] hud ... write=1; the frame at f4700 (>=60 frames after the pick) shows the Meal Power '
           'indicator and about 30:00 under the minimap, f4900 about 29:5x, f5600 counting down; money drops by 1450 in the save '
           'copy (TR-OV-1: a negative command 58 is unproven; if the wallet is unchanged or wrong, restage with --charge none, if it '
           'underflows stop). Frames f3960/f4240 show where the dish menu is; the A timings are provisional until a first run shows '
           'the greeting length (the input list may need one more A).')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def build_plan():
    import math
    import HC_shop_menus as hc
    import HM_shops2 as hm
    import OV_eat_rows as rows
    from W6C_run import BOOT

    shop = json.loads((hm.OUT / 'manifest.json').read_bytes().decode('utf-8-sig'))
    point, = [p for p in shop['points'] if p['name'] == POINT]
    x, y, z = point['xyz']
    x, z = x + math.sin(point['yaw']) * .4, z + math.cos(point['yaw']) * .4
    floor = hc.floor_at(hc.city_floor(), x, y, z)
    require(floor is not None, 'no city floor at the arrival')
    info = json.loads((rows.HC_ROOT / rows.STAGE_NAME / 'manifest.json').read_bytes())
    prices = rows.dish_prices(shop)
    return {'label': LABEL, 'stop_frame': 6700,
            'capture_frames': [3500, 3960, 4240, 4520, 4700, 4900, 5600, 6600],
            'input': ','.join([BOOT, '3650:A:10,3930:A:10,4210:A:10', '4600:B:10']),
            'trace_reads': True, 'supplied_save_seed': 'lumiose-open-01',
            'dy_ingredient': {'release': 'city'},
            'hc_ingredient': {'manifest_sha256': hc.digest((hm.OUT / 'manifest.json').read_bytes()),
                              'travel_position': [round(x, 3), round(floor + .75, 3), round(z, 3)],
                              'storefront': point['storefront'], 'point': POINT},
            'ov_ingredient': {'trigger_sha256': info['trigger_sha256'], 'charge': info['charge'], 'results': info['results'],
                              'expect': {'meal': 15, 'price': prices['09'][0]}},
            'ov_w7': w7.PIN,
            'ov_host': {'module': 'ov-eat', 'log_prefix': '[ov]',
                        'env': {'LARECOMP_OV_EAT': '1', 'LARECOMP_MP_MEAL': 'qa', 'LARECOMP_MP_HUD': 'write'}}}


def write_plan():
    plan = build_plan()
    plan_path = HERE / f'OV_{LABEL}.json'
    spec = {'label': LABEL, 'cwd': HERE.as_posix(), 'timeout_seconds': 2400, 'purpose': PURPOSE,
            'command': [PYTHON, '-B', (HERE / 'OV_run.py').as_posix(), plan_path.as_posix()],
            'env': {'PYTHONIOENCODING': 'utf-8', 'W4T_IDX': 'keep', 'FT_BC': 'on', 'BX_SV_FIXTURE': '1',
                    'LARECOMP_QA_WALL_S': '1500', 'OV_RUN_PLAN': plan_path.as_posix(), 'OV_W7_LAYER': w7.LAYER}}
    plan_path.write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')
    (HERE / f'OV_{LABEL}-spec.json').write_text(json.dumps(spec, indent=1) + '\n', encoding='utf-8')
    return plan['hc_ingredient']['travel_position']


def main(argv):
    if argv == ['plan']:
        print(json.dumps({'arrival': write_plan()}))
        return 0
    check = argv[:1] == ['--check']
    paths = [Path(a) for a in argv[1 if check else 0:]]
    require(len(paths) == 1, __doc__)
    plan = json.loads(paths[0].read_text(encoding='utf-8-sig'))
    require(re.fullmatch(r'ov-[a-z0-9-]{1,24}', plan['label']), 'label must be ov-...')
    require(plan['ov_w7'] == w7.PIN, 'OV W7 layer pin differs')
    w7.checked_table()
    block = plan['ov_host']
    require(block['module'] == 'ov-eat' and block['log_prefix'] == '[ov]' and
            block['env'] == {'LARECOMP_OV_EAT': '1', 'LARECOMP_MP_MEAL': 'qa', 'LARECOMP_MP_HUD': 'write'}, 'ov_host block')
    import MH19_run as m19                                    # applies the MH17/MH18/MH19 runner updates first
    m17, run = m19.m17, m19.run
    run.HOST_JOB, run.HOST_DIR = HOST, 'za-' + HOST
    run.INSTALL_LINES.update({'ov-eat': r'\[ov\] installed', 'meal-power': r'\[mp\] installed'})
    run.VALUES.update({'LARECOMP_OV_EAT': {'1', '2'}, 'LARECOMP_MP_MEAL': {'qa', '1'}, 'LARECOMP_MP_HUD': {'write'}})
    m17.MODULES = {**m17.MODULES, 'ov-eat': '[ov]'}
    run.EXTRA_LAYERS['dy_ingredient'] = 'OV_layer'
    original = run.module_of

    def module_of(p):                                        # two companions beside the module's own switch
        p = json.loads(json.dumps(p))
        env = p['ov_host']['env']
        extra = {k: env.pop(k) for k in ('LARECOMP_MP_MEAL', 'LARECOMP_MP_HUD')}
        module, own, prefix = original(p)
        return module, {**own, **extra}, prefix
    run.module_of = module_of
    module, env, prefix = run.module_of(plan)
    if check:
        run.check(paths)
        print(json.dumps({'ov_run_check': 'passed', 'module': module.key, 'env': sorted(env)}))
        return 0
    require(Path(os.environ.get('OV_RUN_PLAN', '')).resolve() == paths[0].resolve(), 'OV_RUN_PLAN must name the plan file')
    require(os.environ.get('OV_W7_LAYER') == w7.LAYER, 'OV_W7_LAYER must name the pinned flag layer')
    require(run.host_pin() is not None, f'Build and smoke za-{HOST} first')
    host_plan = json.loads((HERE / f'MH_{HOST}-manifest.json').read_bytes())
    require(host_plan.get('ov_eat', {}).get('w7_table') == w7.PIN,
            f'za-{HOST} needs the matching OV W7 row counts and pins')
    require(not (run.QA / plan['label']).exists(), f'{plan["label"]} already used')
    status = run.runner(env)['main'](paths[0])
    if status:
        return status
    log = (run.QA / plan['label'] / 'game.log').read_text(encoding='utf-8', errors='replace')
    seen = {k: bool(re.search(p, log, re.M)) for k, p in {
        'installed': r'^\[ov\] installed 1 mode=1', 'baseline': r'^\[ov\] baseline go=0',
        'eat': r'^\[ov\] eat meal=15 .*ok=1', 'activate': r'^\[mp\] activate meal=15 ok=1 .* ms=1800000',
        'hud': r'^\[mp\] hud .* write=1'}.items()}
    summary = {'ov_run': plan['label'], 'host': run.HOST_DIR, 'log': seen, 'pass': all(seen.values())}
    (run.QA / plan['label'] / 'ov-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return 0 if summary['pass'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
