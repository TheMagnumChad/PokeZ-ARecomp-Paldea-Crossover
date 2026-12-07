"""Run one QA plan on the closed, smoked za-mh-18 host with ONE mh-18 module switched on (MH_module_run rules).

MH17_run.py pointed at mh-18. The plan carries one `<module>_host` block, for example
    "fz_host": {"module": "fz-btl-trace", "env": {"LARECOMP_FZ_BTL_TRACE": "1"}, "log_prefix": "[fz-btl]",
                "layers": {"w6c_ingredient": "W6C_t1_layer"}}
MH_module_run's rules apply unchanged (only that module's switch; the boot gate reports exactly it; its own
`installed 1` line; no other module's install line). This runner points them at mh-18, adds the later modules'
install lines to the foreign-line list in memory, registers the plan's layer ingredient (whitelisted below), and
requires the built host to carry the module's log marker. A summary (plus the module's own readout) goes to
<qa run>/mh-module-run.json. The fz-btl-trace readout is the FZ_btl_trace.md comparison table input.

usage: MH18_run.py <plan.json>            lead slot (fz-bi-spec.json, fz-sp-spec.json)
       MH18_run.py --check <plan.json>    static: plan rules, label, layers, host (if built). No game.
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import MH17_run as m17  # noqa: E402  (also applies its MH_module_run launch-anchor and install-line updates)

run = m17.run
run.HOST_JOB = 'mh-18'
run.HOST_DIR = 'za-' + run.HOST_JOB
run.INSTALL_LINES.update({'fz-btl-trace': r'\[fz-btl\] installed'})
run.VALUES.update({'LARECOMP_FZ_BTL_TRACE': {'1'}})
LAYERS = {**m17.LAYERS, 'w6c_ingredient': m17.LAYERS['w6c_ingredient'] | {'W6C_t1_layer'}}
MODULES = {**m17.MODULES, 'fz-btl-trace': '[fz-btl]'}   # this runner's modules and host markers
m17.LAYERS, m17.MODULES = LAYERS, MODULES


def fz_readout(log):
    lines = [line for line in log.splitlines() if line.startswith('[fz-btl] ')]
    kinds, last, beats, sites = {}, {}, {}, {}
    for line in lines:
        parts = line.split()
        if len(parts) < 3:
            continue
        kind, site = parts[1], parts[2]
        kinds[kind] = kinds.get(kind, 0) + 1
        frame = re.search(r'\bf=(\d+)', line)
        if frame and kind != 'installed':
            last[site] = max(last.get(site, 0), int(frame.group(1)))
        if kind == 'beat':
            n = int(re.search(r'\bn=(\d+)', line).group(1))
            beats.setdefault(site, []).append((int(frame.group(1)), n))
        sites.setdefault(site, 0)
        sites[site] += 1
    # A polled wait: a site still beating at the end of the run with ~one call per frame between its last beats.
    polled = {s: {'last_f': b[-1][0], 'calls_per_frame': round((b[-1][1] - b[-4][1]) / max(1, b[-1][0] - b[-4][0]), 2)}
              for s, b in beats.items() if len(b) >= 4}
    grab = lambda pattern: [m.group(0) for m in re.finditer(pattern, log, re.M)]
    return {'line_kinds': kinds, 'lines_per_site': sites, 'last_frame_per_site': last, 'polled_tail': polled,
            'installed': grab(r'^\[fz-btl\] (?:installed|claim-missing) .*$')[:14],
            'topics': grab(r'^\[fz-btl\] topic .*$')[-80:],
            'species': grab(r'^\[fz-btl\] species .*$')[-40:],
            'moves': grab(r'^\[fz-btl\] move .*$')[-40:],
            'fighters': grab(r'^\[fz-btl\] fighter .*$')[-40:],
            'partners': grab(r'^\[fz-btl\] partner .*$')[-40:],
            'calls': grab(r'^\[fz-btl\] (?:enter|exit) .*$')[-60:],
            'line_cap': bool(grab(r'^\[fz-btl\] line cap'))}


def readout(module, label):
    if module.key != 'fz-btl-trace':
        return m17.readout(module, label)
    return fz_readout((run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace'))


def main(argv):
    check = argv[:1] == ['--check']
    paths = [Path(a) for a in argv[1 if check else 0:]]
    run.require(len(paths) == 1, __doc__)
    plan = json.loads(paths[0].read_text(encoding='utf-8-sig'))
    module, env, prefix = run.module_of(plan)
    run.require(module.key in MODULES and prefix == MODULES[module.key], f'not an mh-18 runner module: {module.key}')
    layers = m17.layers_of(plan, m17.block_of(plan))
    if check:
        run.check(paths)
        print(json.dumps({'mh18_run_check': 'passed', 'module': module.key, 'layers': layers,
                          'host_marker': m17.host_marker(module) if run.host_pin() else 'za-mh-18 not built yet'}))
        return 0
    run.require(run.host_pin() is not None, 'Build and smoke za-mh-18 first (MH_mh-18-build-spec.json, -19 smokes)')
    run.require(m17.host_marker(module), f'za-mh-18 has no {MODULES[module.key]} marker: not the mh-18 merge')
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
