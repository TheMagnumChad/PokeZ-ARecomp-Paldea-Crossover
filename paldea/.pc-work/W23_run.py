"""W23 lead run on the merged mh-08 host (W23_player_scale.md): the Z-A player beside Nemona (W6C w6c-04 placement,
Z-A jogger_f stand-in) in p1_wrld, at default scale, then scaled by LARECOMP_W23_PLAYER_SCALE=sv inside a QA window,
then restored, with camera turns that frame the pair and the surroundings (props, fences) in every phase.

Plan (fresh label): W23_scale-a01.json -> w23-scale-a01 (spec W23_scale-a01-spec.json).
The W6C layer is the confirmed w6c-04 base (W6C_run.ingredient / W6C_layer), arrival 2 units +x of Nemona as in
the W6C Nemona run; the host is mh-08 with only the W23 switch and its two QA data inputs set.

usage: W23_run.py --check            static: plan == generator, label unused, W6C dry check, W23 rules; no game
       W23_run.py --specs            (re)write the plan and spec JSON next to this file
       W23_run.py <plan.json>        lead slot only, one plan per job
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
HOST_DIR, HOST_JOB = 'za-mh-08', 'mh-08'
SWITCH, FROM, UNTIL = 'LARECOMP_W23_PLAYER_SCALE', 'LARECOMP_W23_PLAYER_SCALE_FROM', 'LARECOMP_W23_PLAYER_SCALE_UNTIL'
LABEL = 'w23-scale-a01'
PLAN = HERE / 'W23_scale-a01.json'
SPEC = HERE / 'W23_scale-a01-spec.json'
SCALE_FROM, SCALE_UNTIL = 10200, 12700
PURPOSE = (
    'W23 player scale on mh-08 (LARECOMP_W23_PLAYER_SCALE=sv, factor 0.9124 = SV player head height / Z-A player '
    'head height). Arrive 2 units +x of Nemona (W6C w6c-04 placement, Z-A jogger_f stand-in) on the p1_wrld beach. '
    'f8900-f10060 default scale: face Nemona, two 90-degree camera turns. From f10200 scaled: the same views back, a '
    'short walk out and back, a 360-degree camera sweep (look for fences, rocks, any SV prop). From f12700 restored to '
    '1.0 at the sweep\'s last camera. Needed: the [w23] lines (installed, area p1_wrld imported 1, bind, wrote, matrix '
    'follows|ignored, restore), and a frame-by-frame look at the player\'s height against Nemona: default frames 9420/'
    '9760/10060 vs scaled 10960/10660/10300; restored 12760 vs scaled 12560. Feet must stay on the ground, the camera '
    'must still frame the player, and walking must animate normally while scaled.')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def control():
    import W6C_build as B
    from W6C_run import BOOT, SEED, ingredient
    from W4_streamed_world import ground_point
    B.use_stage(B.TRAINER_STAGE)
    x, y, z = json.loads((B.OVERLAY / 'overlay-manifest.json').read_text())['npc_positions']['npc_pld_w6_nemona']
    start = list(ground_point(x + 2.0, z, source_y=y))      # the W6C Nemona arrival: 2 units +x, 1.5 lift
    keys = [BOOT,
            '9300:STICK_LEFT:5',                                          # face Nemona (she stands at -x)
            '9500:RSTICK_RIGHT:180', '9800:RSTICK_RIGHT:180',             # default: two 90-degree turns
            '10400:RSTICK_LEFT:180', '10700:RSTICK_LEFT:180',             # scaled: the same views back
            '11000:STICK_RIGHT:60', '11200:STICK_LEFT:60',                # scaled: walk out and back
            *(f'{t}:RSTICK_RIGHT:180' for t in (11400, 11700, 12000, 12300)),   # scaled: 360-degree sweep
            '12800:RSTICK_LEFT:120']                                      # restored: one more angle
    caps = [4220, 8900, 9260, 9420, 9760, 10060,                  # default
            10300, 10660, 10960, 11040, 11240, 11660, 11960, 12260, 12560,   # scaled
            12760, 12960]                                         # restored
    stop = 13100
    require(len(caps) <= 18 and 30 <= stop <= 17200 and max(caps) < stop and caps == sorted(caps), 'frames')
    require(caps[5] < SCALE_FROM < caps[6] and caps[14] < SCALE_UNTIL < caps[15], 'phase boundaries')
    return {'label': LABEL, 'stop_frame': stop, 'capture_frames': caps, 'input': ','.join(keys), 'trace_reads': True,
            'supplied_save_seed': SEED, 'w6c_ingredient': ingredient(start, B.TRAINER_STAGE),
            'w23_host': {'module': 'w23', 'log_prefix': '[w23]',
                         'env': {SWITCH: 'sv', FROM: str(SCALE_FROM), UNTIL: str(SCALE_UNTIL)}}}


def plan_env(plan):
    block = plan['w23_host']
    require(block['module'] == 'w23' and block.get('log_prefix') == '[w23]', 'expected the w23 module block')
    env = dict(block['env'])
    require(set(env) <= {SWITCH, FROM, UNTIL} and SWITCH in env, 'W23 takes only its switch and QA frames')
    require(env[SWITCH] in ('trace', 'sv', 'nemona') or re.fullmatch(r'[01]\.\d{1,4}', env[SWITCH]), 'mode')
    for key in (FROM, UNTIL):
        require(key not in env or 30 <= int(env[key]) <= 17200, f'{key} range')
    return env


def check_plan(path):
    import MH_module_run as run
    plan = json.loads(Path(path).read_bytes())
    require(Path(path).resolve() == PLAN.resolve() and plan == control(), 'Expected the exact W23 plan')
    require(not (run.QA / plan['label']).exists(), f'{plan["label"]} already used')
    return plan, plan_env(plan)


def write_specs():
    plan = control()
    PLAN.write_text(json.dumps(plan, indent=2) + '\n', encoding='utf-8')
    SPEC.write_text(json.dumps({'label': f'paldea-unified-za-{LABEL}', 'purpose': PURPOSE, 'cwd': HERE.as_posix(),
                                'timeout_seconds': 2400,
                                'command': [PY, '-B', (HERE / 'W23_run.py').as_posix(), PLAN.as_posix()],
                                'env': {'PYTHONIOENCODING': 'utf-8'}}, indent=2) + '\n', encoding='utf-8')
    return [PLAN.name, SPEC.name]


def check():
    import W6C_layer
    import W23_build
    plan, env = check_plan(PLAN)
    text = W23_build.HOOK.read_bytes().decode('utf-8').replace('\r\n', '\n')
    W23_build.static_rules(text)
    try:
        import MH_build as mh
        merged = any(m.key == 'w23' for m in mh.modules_for(HOST_JOB))
    except ValueError:
        merged = False
    print(json.dumps({'static_check': 'passed', 'plan': PLAN.name, 'label': plan['label'], 'env': env,
                      'factors': W23_build.generated(), 'w6c_dry_check': W6C_layer.dry_check(plan['w6c_ingredient']),
                      'host': f'{HOST_DIR} ({"w23 merged" if merged else "mh-08 not composed yet: see W23_player_scale.md"})'},
                     indent=1, default=str))
    return 0


def log_checks(label, env):
    import MH_module_run as run
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    lines = [line for line in log.splitlines() if line.startswith('[w23] ')]
    installed = re.findall(r'^\[w23\] installed 1 mode=(\S+) factor=([\d.]+) from=(\d+) until=(\d+) hooks=3$', log, re.M)
    areas = re.findall(r'^\[w23\] area (\d+) (\S+) imported (\d) epoch (\d+)$', log, re.M)
    wrote = re.findall(r'^\[w23\] wrote (\d+) area (\S+) actor \w+ ([\d.]+) -> ([\d.]+) ', log, re.M)
    restore = re.findall(r'^\[w23\] restore (\d+) area (\S+) actor \w+ ([\d.]+) -> ([\d.]+) ', log, re.M)
    matrix = re.findall(r'^\[w23\] matrix (\d+) norm ([\d.]+) want ([\d.]+) (follows|ignored)$', log, re.M)
    refuse = [line for line in lines if line.startswith('[w23] refuse ')]
    factor = float(installed[0][1]) if installed else None
    passed = bool(installed and installed[0][0] == env[SWITCH] and
                  any(a == 'p1_wrld' and i == '1' for _, a, i, _ in areas) and
                  any(int(f) >= SCALE_FROM and a == 'p1_wrld' and abs(float(n) - factor) < 1e-4 for f, a, _, n in wrote) and
                  any(int(f) >= SCALE_UNTIL and float(n) == 1.0 for f, _, _, n in restore))
    return {'installed': installed[:1], 'areas': areas[:6], 'wrote': wrote[:6], 'restore': restore[:6],
            'matrix': matrix[:6], 'refuse': refuse[:6], 'player': [l for l in lines if l.startswith('[w23] player')][:4],
            'bind': [l for l in lines if l.startswith('[w23] bind')][:4], 'log_passed': passed}


def run_plan(path):
    import MH_build as mh
    import MH_module_run as run
    plan, env = check_plan(path)
    run.HOST_DIR, run.HOST_JOB = HOST_DIR, HOST_JOB
    require(any(m.key == 'w23' for m in mh.modules_for(HOST_JOB)), 'mh-08 has no w23 module yet (W23_player_scale.md)')
    module, module_env, prefix = run.module_of(plan)
    require(module_env == env and prefix == '[w23]', 'MH module block differs')
    require(run.host_pin() is not None, 'Build and smoke mh-08 first')
    runner = run.runner(env)
    runner['LAYERS']['w6c_ingredient'] = 'W6C_layer'
    status = runner['main'](Path(path))
    if status:
        return status
    summary = {'label': plan['label'], 'host': HOST_DIR, **run.log_checks(module, env, prefix, plan['label']),
               'w23': log_checks(plan['label'], env), 'visual_review': 'pending'}
    (run.QA / plan['label'] / 'w23-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return int(not summary['w23']['log_passed'])


if __name__ == '__main__':
    sys.modules['W23_run'] = sys.modules[__name__]
    args = sys.argv[1:]
    if args == ['--check']:
        raise SystemExit(check())
    if args == ['--specs']:
        print('\n'.join(write_specs()))
        raise SystemExit(0)
    if len(args) != 1:
        raise SystemExit(__doc__)
    raise SystemExit(run_plan(Path(args[0])))
