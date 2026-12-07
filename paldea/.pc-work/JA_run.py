"""JA: one ride capture plan on a closed MH host with ja-ride and w8-ride.

The plan carries a `ja_ride_host` block ({"module": "ja-ride", "env": {"LARECOMP_JA_RIDE": "a|b|trace"},
"log_prefix": "[ja]"}), the w8-ride switch `"w8_ride_env": {"LARECOMP_QA_RIDE": "1"}` (mount with R), and the one
private layer "ja_ride": {"revision": 1|2, "travel_position": [x, y, z]} (legacy: 1|2 without travel).
run_unified_za_qa mounts one layer key per plan; JA_run.mount does, in order:
  za_w4_area_layer.mount      the W4 area containing the carrier roots and, when requested, its travel route
  JA_carrier_stage.mount_forms  the GE/W12 ride forms (GK) without the Wild Zone 1 encounter swap
  JA_carrier_stage.mount        the two parked named carriers ja_ride_a|b (ride form, form 1)
  JA_rider_set.mount            the SV rider sets as NEW clips (p0_01_*|p0_02_*); no on-foot clip replaced
  JG_ride_graph.mount           value 2 only: p0_base.tracs|.tracr with category-1|2 ride states on all 7 layers
                                (replaces the two stock members; needs the rider set above)
JA_MH_HOST selects a registered JA descendant (default mh-25). Uses W8T_trace_run's launch-anchor fix and requires
the selected host's "[mh-gate] ... merged host, 2 module switches set",
"[qa-ride] installed 1" and "[ja] installed 1".
usage: JA_run.py <plan.json>            lead slot (ja-ride-b02-spec.json; b01 = no graph layer)
       JA_run.py --check <plan.json>    static: plan rules, label, stages, JA_build check, merge/host state. No game.
"""
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import W8T_trace_run as trace  # noqa: E402  (launch-anchor fix + MH_module_run)

run = trace.run
run.HOST_JOB = 'mh-25'
run.HOST_DIR = 'za-mh-25'
base_runner = run.runner
LAYER = 'ja_ride'
JA_ENV, RIDE_ENV = 'LARECOMP_JA_RIDE', 'LARECOMP_QA_RIDE'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def layer_options(value):
    from math import isfinite

    revision = value
    travel = None
    if isinstance(value, dict):
        revision = value.get('revision')
        travel = value.get('travel_position')
        require(isinstance(travel, list) and len(travel) == 3
                and all(type(axis) in (int, float) and isfinite(axis) for axis in travel),
                'ja_ride.travel_position must be three finite coordinates')
    require(type(revision) is int and revision in (1, 2), 'ja_ride revision must be 1 or 2')
    return revision, travel


def mount(value, data):
    """Mount the world into fresh QA data before installing the riding overlays."""
    import JA_carrier_stage as carriers
    import JA_rider_set as rider
    import W12_mount
    import za_w4_area_layer as world

    revision, travel = layer_options(value)
    area = world.mount({'area': carriers.AREA, 'travel_position': travel}, data, link_readonly_assets=True)
    for mod in ('gk', 'ja'):
        W12_mount.guard(Path(data).resolve() / 'mods' / mod)
    out = {'world': area, 'forms': carriers.mount_forms(1, data),
           'carriers': carriers.mount(1, data), 'rider': rider.mount(1, data)}
    if revision == 2:
        import JG_ride_graph as graph
        out['graph'] = graph.mount(1, data)
    return out


def runner(env):
    scope = base_runner(env)
    scope['LAYERS'][LAYER] = 'JA_run'
    return scope


def plan_rules(plan):
    block = plan.get('ja_ride_host')
    require(isinstance(block, dict) and block.get('module') == 'ja-ride' and block.get('log_prefix') == '[ja]',
            'no ja-ride host block')
    env = block.get('env')
    require(isinstance(env, dict) and set(env) == {JA_ENV} and env[JA_ENV] in ('a', 'b', 'trace'),
            f'{JA_ENV}=a|b|trace only')
    require(plan.get('w8_ride_env') == {RIDE_ENV: '1'}, f'w8_ride_env must be {{"{RIDE_ENV}": "1"}}')
    layer_options(plan.get(LAYER))
    require('iw_rider_seat' not in plan, 'IW replaced the on-foot clips; JA adds a separate set')
    require(re.fullmatch(r'[a-z0-9-]{1,32}', plan.get('label', '')) and not (run.QA / plan['label']).exists(),
            'label unused and QA-shaped')
    return dict(env, **plan['w8_ride_env'])


def select_host():
    from JA_build import LABEL, carries_ride

    label = os.environ.get('JA_MH_HOST', LABEL)
    require(carries_ride(label), f'{label} is not a registered ja-ride host')
    run.HOST_JOB = label
    run.HOST_DIR = f'za-{label}'


def check(path):
    import JA_build
    import JA_carrier_stage as carriers
    import JA_rider_set as rider
    from CH_services import world_roots
    from za_w4_area_layer import route

    plan = json.loads(path.read_text(encoding='utf-8-sig'))
    env = plan_rules(plan)
    revision, travel = layer_options(plan[LAYER])
    overlay, roots = world_roots(carriers.AREA)
    for name in roots:
        require((overlay / name).is_file(), f'W4 carrier root is missing: {name}')
    if travel is not None:
        route(carriers.AREA, travel)
    carriers.sealed()
    man = json.loads((rider.STAGE / 'ja-manifest.json').read_text(encoding='utf-8'))
    require(sorted(man['clips']) == sorted(rider.clips()), 'rider set stage differs from JA_rider_set.clips()')
    from contextlib import redirect_stdout
    import io
    with redirect_stdout(io.StringIO()):
        built = JA_build.check()
    if revision == 2:
        import JG_ride_graph as graph
        with redirect_stdout(io.StringIO()):
            require(graph.check() == 0, 'JG_ride_graph check failed')
    host = run.host_pin()
    print(json.dumps({'static_check': 'passed', 'plan': path.name, 'label': plan['label'], 'env': env,
                      'layer': {LAYER: plan[LAYER]}, 'ja_build': {'install': built['install'], 'claims': built['hooked_entries']},
                      'host_label': run.HOST_JOB,
                      'host': run.HOST_DIR if host else f'{run.HOST_DIR} not built yet'}, indent=1))
    return 0


def log_checks(label, env):
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    gate = re.findall(rf'\[mh-gate\] {re.escape(run.HOST_JOB)} merged host, (\d+) module switches set', log)
    require(gate and all(int(n) == 2 for n in gate), f'MH boot gate: {gate}')
    for key, value in env.items():
        require(f'[mh-gate] module switch {key}={value}' in log, f'gate did not log {key}')
    require(re.search(r'^\[qa-ride\] installed 1 ', log, re.M), 'qa-ride not installed')
    require(re.search(r'^\[ja\] installed 1 ', log, re.M), 'ja-ride not installed')
    kinds = {}
    for line in log.splitlines():
        if line.startswith('[ja] '):
            word = line[5:].split()[0] if line[5:].split() else ''
            kinds[word] = kinds.get(word, 0) + 1
    return {'module_lines': kinds, 'installed': re.findall(r'^\[(?:ja|qa-ride)\] installed .*$', log, re.M)[:3]}


def main(argv):
    is_check = argv[:1] == ['--check']
    paths = [Path(a) for a in argv[1 if is_check else 0:]]
    require(len(paths) == 1, __doc__)
    select_host()
    if is_check:
        return check(paths[0])
    plan = json.loads(paths[0].read_text(encoding='utf-8-sig'))
    env = plan_rules(plan)
    require(run.host_pin() is not None, f'Build and smoke {run.HOST_DIR} first')
    status = runner(env)['main'](paths[0])
    if status:
        return status
    summary = {'mh_module_run': 'ja-ride+w8-ride', 'label': plan['label'], 'host': run.HOST_DIR,
               **log_checks(plan['label'], env)}
    (run.QA / plan['label'] / 'mh-module-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
