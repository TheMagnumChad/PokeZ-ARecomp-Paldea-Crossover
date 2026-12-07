"""Run one TR-KE trace plan on the closed, smoked za-mh-24 host (MH_module_run rules, KR 2026-12-01).

MH19_run.py pointed at mh-24 for the egg module `hj3-egg` in trace mode. The module needs the picnic module on
(hj3_install refuses without LARECOMP_HJ_PICNIC=1), so the plan's `hj3_host` env holds exactly two switches:
    "hj3_host": {"module": "hj3-egg", "env": {"LARECOMP_HJ_EGG": "trace", "LARECOMP_HJ_PICNIC": "1"},
                 "log_prefix": "[hj3]"}
MH_module_run's rules otherwise apply unchanged (the boot gate reports exactly these two switches; the module's own
`[hj3] installed 1` line; no other module's install line, the picnic module's own lines excepted). Observe-only: the
trace never writes main.hjx or a guest byte. The summary (plus the TR-KE readout) goes to <qa run>/mh-module-run.json.

usage: KR_run.py <plan.json>            lead slot (KR_kr-egg-cap-01-spec.json, KR_kr-egg-bench-01-spec.json)
       KR_run.py --check <plan.json>    static: plan rules, label, host (if built). No game.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import MH19_run as m19  # noqa: E402  (applies the MH17/MH18/MH19 runner updates first)

m17, run = m19.m17, m19.run
run.HOST_JOB = 'mh-24'
run.HOST_DIR = 'za-' + run.HOST_JOB
run.INSTALL_LINES.update({'hj3-egg': r'\[hj3\] installed'})
run.VALUES.update({'LARECOMP_HJ_EGG': {'trace'}, 'LARECOMP_HJ_PICNIC': {'1'}})
COMPANION = 'LARECOMP_HJ_PICNIC'
MODULES = {'hj3-egg': '[hj3]'}
m17.MODULES = {**m17.MODULES, **MODULES}
_module_of = run.module_of


def module_of(plan):
    """MH_module_run.module_of with the one declared companion switch (the picnic) allowed beside the module's."""
    plan = deepcopy(plan)
    blocks = [plan[k] for k in plan if k.endswith('_host') and isinstance(plan[k], dict) and 'module' in plan[k]]
    run.require(len(blocks) == 1, 'expected one <module>_host block')
    env = blocks[0].get('env')
    run.require(isinstance(env, dict) and env.get(COMPANION) == '1' and env.get('LARECOMP_HJ_EGG') == 'trace' and
                set(env) == {COMPANION, 'LARECOMP_HJ_EGG'}, 'env must be exactly LARECOMP_HJ_EGG=trace + LARECOMP_HJ_PICNIC=1')
    del env[COMPANION]
    module, own, prefix = _module_of(plan)
    run.require(module.key == 'hj3-egg' and prefix == '[hj3]', f'not the egg trace module: {module.key} {prefix}')
    return module, {**own, COMPANION: '1'}, prefix


def log_checks(module, env, prefix, label):
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    gate = re.findall(rf'\[mh-gate\] {run.HOST_JOB} merged host, (\d+) module switches set', log)
    run.require(gate and all(int(n) == len(env) for n in gate), f'MH boot gate missing or reports other switches: {gate}')
    for key in env:
        run.require(f'[mh-gate] module switch {key}={env[key]}' in log, f'gate did not log {key}')
    others = sorted({m.group(0) for key, pattern in run.INSTALL_LINES.items() if key != module.key
                     for m in re.finditer(pattern + r'(?![ \t]+0\b)', log)})
    run.require(not others, f'another merged module ran: {others}')
    own = [line for line in log.splitlines() if line.startswith(prefix)]
    run.require(any(line.startswith(f'{prefix} installed 1 ') for line in own), f'no "{prefix} installed 1" line')
    run.require(any(' mode=trace hooks=8/8 ' in line for line in own if line.startswith(f'{prefix} installed 1 ')),
                'the trace claims (7/7) are not all installed')
    kinds = {}
    for line in own:
        words = line[len(prefix):].split()
        word = ' '.join(words[:2]) if words[:1] == ['trace'] and len(words) > 1 else (words[0] if words else '')
        kinds[word] = kinds.get(word, 0) + 1
    return {'gate_switches': sorted(env), 'module_lines': kinds,
            'installed': [line for line in own if line.startswith(f'{prefix} installed')][:2]}


def readout(label):
    """TR-KE-1/2/3 table input: every [hj3] trace line, split per site (the lead reads the values off these)."""
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    grab = lambda pattern: [m.group(0) for m in re.finditer(pattern, log, re.M)]   # noqa: E731
    return {'gift_add': grab(r'^\[hj3\] trace gift_add .*$')[:40], 'bench': grab(r'^\[hj3\] trace bench .*$')[:20],
            'bind': grab(r'^\[hj3\] trace bind .*$')[:20], 'watch': grab(r'^\[hj3\] trace watch .*$')[:60],
            'party_ref': grab(r'^\[hj3\] trace party_ref .*$')[:60],
            'slot_get': grab(r'^\[hj3\] trace slot_get .*$')[:80],
            'line_cap': bool(grab(r'^\[hj3\] line cap')),
            'claim_missing': grab(r'^\[hj3\] claim-missing .*$')}


def main(argv):
    check = argv[:1] == ['--check']
    paths = [Path(a) for a in argv[1 if check else 0:]]
    run.require(len(paths) == 1, __doc__)
    plan = json.loads(paths[0].read_text(encoding='utf-8-sig'))
    module, env, prefix = run.module_of(plan)
    if check:
        run.check(paths)
        print(json.dumps({'kr_run_check': 'passed', 'module': module.key, 'env': sorted(env),
                          'host_marker': m17.host_marker(module) if run.host_pin() else 'za-mh-24 not built yet'}))
        return 0
    run.require(run.host_pin() is not None, 'Build and smoke za-mh-24 first (MH_mh-24-build-spec.json, -25 smokes)')
    run.require(m17.host_marker(module), 'za-mh-24 has no [hj3] marker: not the mh-24 merge')
    run.require(not (run.QA / plan['label']).exists(), f'{plan["label"]} already used')
    scope = run.runner(env)
    status = scope['main'](paths[0])
    if status:
        return status
    summary = {'mh_module_run': module.key, 'label': plan['label'], 'host': run.HOST_DIR,
               **log_checks(module, env, prefix, plan['label']), 'readout': readout(plan['label'])}
    (run.QA / plan['label'] / 'mh-module-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary)[:1500])
    return 0


run.module_of = module_of


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
