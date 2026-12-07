"""Run one QA plan on the closed, smoked za-mh-19 host with ONE mh-19 module switched on (MH_module_run rules).

MH18_run.py pointed at mh-19 (HR_followers.md). The plan carries one `<module>_host` block, for example
    "fol_host": {"module": "fol-follow", "env": {"LARECOMP_FOL": "follow"}, "log_prefix": "[fol]"}
MH_module_run's rules apply unchanged (only that module's switch; the boot gate reports exactly it; its own
`installed 1` line; no other module's install line). This runner points them at mh-19, adds the fol install line to
the foreign-line list in memory and requires the built host to carry the module's log marker. The fol-follow readout
(fol_readout) is the HR_followers.md evidence table input; HR_run.py uses it for the HH Sunflora variant.

usage: MH19_run.py <plan.json>            lead slot
       MH19_run.py --check <plan.json>    static: plan rules, label, layers, host (if built). No game.
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import MH18_run as m18  # noqa: E402  (applies the MH17/MH18 runner updates first)

m17, run = m18.m17, m18.run
run.HOST_JOB = 'mh-19'
run.HOST_DIR = 'za-' + run.HOST_JOB
run.INSTALL_LINES.update({'fol-follow': r'\[fol\] installed'})
run.VALUES.update({'LARECOMP_FOL': {'trace', 'follow', 'face'}})
MODULES = {**m18.MODULES, 'fol-follow': '[fol]'}
m17.MODULES = MODULES


def fol_readout(log):
    """Per candidate: binds, losses/rebinds, slot moves and snaps, the last slot position; releases and homes."""
    lines = [line for line in log.splitlines() if line.startswith('[fol] ')]
    per = {}
    for line in lines:
        c = re.search(r'\bcand=(\d+)', line)
        if not c:
            continue
        kind = line.split()[1]
        d = per.setdefault(int(c.group(1)), {})
        d[kind] = d.get(kind, 0) + 1
        if kind == 'slot':
            d['last_slot'] = int(re.search(r'\bslot=(\d+)', line).group(1))
            d['snaps'] = d.get('snaps', 0) + (' snap=1 ' in line)
    grab = lambda pattern: [m.group(0) for m in re.finditer(pattern, log, re.M)]   # noqa: E731
    followers = [int(m.group(1)) for m in re.finditer(r'^\[fol\] slot .* followers=(\d+)$', log, re.M)]
    return {'candidates': per, 'max_followers': max(followers, default=0),
            'installed': grab(r'^\[fol\] (?:installed|claim-missing) .*$')[:3],
            'flags': grab(r'^\[fol\] flags .*$')[:6], 'releases': grab(r'^\[fol\] release .*$'),
            'homes': grab(r'^\[fol\] home .*$')[:32], 'lost': grab(r'^\[fol\] lost .*$')[:32],
            'line_cap': bool(grab(r'^\[fol\] line cap'))}


def readout(module, label):
    if module.key != 'fol-follow':
        return m18.readout(module, label)
    return fol_readout((run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace'))


def main(argv):
    check = argv[:1] == ['--check']
    paths = [Path(a) for a in argv[1 if check else 0:]]
    run.require(len(paths) == 1, __doc__)
    plan = json.loads(paths[0].read_text(encoding='utf-8-sig'))
    module, env, prefix = run.module_of(plan)
    run.require(module.key in MODULES and prefix == MODULES[module.key], f'not an mh-19 runner module: {module.key}')
    layers = m17.layers_of(plan, m17.block_of(plan))
    if check:
        run.check(paths)
        print(json.dumps({'mh19_run_check': 'passed', 'module': module.key, 'layers': layers,
                          'host_marker': m17.host_marker(module) if run.host_pin() else 'za-mh-19 not built yet'}))
        return 0
    run.require(run.host_pin() is not None, 'Build and smoke za-mh-19 first (MH_mh-19-build-spec.json, -20 smokes)')
    run.require(m17.host_marker(module), f'za-mh-19 has no {MODULES[module.key]} marker: not the mh-19 merge')
    run.require(not (run.QA / plan['label']).exists(), f'{plan["label"]} already used')
    scope = run.runner(env)
    scope['LAYERS'].update(layers)
    status = scope['main'](paths[0])
    if status:
        return status
    summary = {'mh_module_run': module.key, 'label': plan['label'], 'host': run.HOST_DIR,
               **run.log_checks(module, env, prefix, plan['label']), 'readout': readout(module, plan['label'])}
    (run.QA / plan['label'] / 'mh-module-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
