"""HR variant run: one HH Artazon control (HH_sunflora.py fol-specs) on the closed, smoked za-mh-19b host with MH-FOL
switched on (LARECOMP_FOL=anim). See HR_followers.md.

HH_run.run unchanged (HH roots, seed checks, PG, W25 flag checks), with run_unified_za_qa supplied by MH_module_run
for za-mh-19b and the plan's one fol_host block (W25M_run's shim). Afterwards: MH_module_run log checks (the boot gate
reports exactly LARECOMP_FOL, the module's own installed 1 line, no other module's line) and the FOL evidence:
  seed     install line only
  follow   >= 1 candidate bound and moved onto a slot; reports max followers vs the found count (min(found, 10)).
           `full` when they agree, `partial` otherwise (a lawn copy that is not streamed in near the player cannot
           follow; that is the TR-HR-2 question, not a module failure)
  release  a release line for the kusa group, and a home line for every candidate that held a slot in this run
Summary: <qa run>/hr-run.json.

usage: HR_run.py --stock --tf7 --doubles skip --w12 03b <control.json>    lead slot (hr-ready.txt order)
       HR_run.py --check <control.json>...                              static: plan rules, host (if built). No game.
"""
import json
from pathlib import Path
import sys
import types

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import IR_tf21 as IR  # noqa: E402

READY = IR.ready('hr-ready.txt')
EVIDENCE = ('seed', 'follow', 'release')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def plan_rules(run, plan):
    module, env, prefix = run.module_of(plan)
    require(module.key == 'fol-follow' and prefix == '[fol]', f'{module.key} is not MH-FOL')
    require(env.get('LARECOMP_FOL') in ('trace', 'follow', 'face', 'anim'), 'LARECOMP_FOL=trace|follow|face|anim')
    v = plan.get('fol_variant')
    require(isinstance(v, dict) and v.get('evidence') in EVIDENCE and isinstance(v.get('found'), int),
            'missing fol_variant block')
    value = plan['w6t_ingredient']
    require(value.get('hh_root') and value.get('w25_layout') == 'field', 'HR controls run on the HH stage')
    require(plan['label'] in ('k2e', 'k2f', 'k2g', 'k2h', 'k2i', 'k2j', 'k2k', 'k2l', 'k2m', 'k2n', 'k2o', 'k2p', 'k2q', 'k2r', 'k2s'), 'HR labels are hr-k-* (-tf21: rr-k-*)')
    return module, env, prefix, v


def evidence(readout, v):
    cands = readout['candidates']
    moved = sorted(c for c, d in cands.items() if d.get('slot'))
    out = {'bound': sorted(c for c, d in cands.items() if d.get('bound')), 'moved': moved,
           'max_followers': readout['max_followers'], 'expected': min(v['found'], 10)}
    if v['evidence'] == 'follow':
        out['pass'] = bool(moved)
        out['grade'] = 'full' if readout['max_followers'] == out['expected'] else 'partial'
    elif v['evidence'] == 'release':
        homed = {int(line.split('cand=')[1].split()[0]) for line in readout['homes']}
        out['pass'] = bool(readout['releases']) and set(moved) <= homed
        out['homed'] = sorted(homed)
    else:
        out['pass'] = bool(readout['installed'])
    return out


def fol_ready(variant_specs):
    """hr-ready.txt: the mh-19b build, its two smokes, then the HR variant chain (in leg order)."""
    lines = [HERE / 'MH_mh-19b-build-spec.json', HERE / 'MH_mh-smk-play-20b2-spec.json',
             HERE / 'MH_mh-smk-cont-20b2-spec.json', *variant_specs]
    READY.write_text(''.join(Path(p).as_posix() + '\n' for p in lines), encoding='utf-8')
    return lines


def main(argv):
    import MH19_run as m19
    run = m19.run
    run.HOST_JOB, run.HOST_DIR = 'mh-19b', 'za-mh-19b'
    run.VALUES['LARECOMP_FOL'].add('anim')
    check = '--check' in argv
    paths = [Path(a) for a in argv if a.endswith('.json')]
    if check:
        for path in paths:
            plan = json.loads(path.read_text(encoding='utf-8-sig'))
            module, env, _, v = plan_rules(run, plan)
            require(not (run.QA / plan['label']).exists(), f'{plan["label"]} already used')
            print(json.dumps({'hr_run_check': 'passed', 'label': plan['label'], 'env': env, 'evidence': v['evidence'],
                              'host': 'built' if run.host_pin() else 'za-mh-19b not built yet'}))
        return 0
    require(len(paths) == 1, 'one control per slot job')
    import HH_run as hh
    path = paths[0]
    plan = json.loads(path.read_text(encoding='utf-8-sig'))
    module, env, prefix, v = plan_rules(run, plan)
    require(run.host_pin() is not None, 'Build and smoke za-mh-19b first (hr-ready.txt order)')
    require(m19.m17.host_marker(module), 'za-mh-19b has no [fol] marker: not the mh-19b merge')
    scope = run.runner(env)                       # za-mh-19b + LARECOMP_FOL, in memory
    shim = types.ModuleType('run_unified_za_qa')
    shim.__dict__.update(scope)
    sys.modules['run_unified_za_qa'] = shim       # W25_run.run imports it by name
    status = hh.run(path)
    summary = {'hr_run': module.key, 'label': plan['label'], 'host': run.HOST_DIR, 'hh_run_status': status}
    if (run.QA / plan['label'] / 'game.log').is_file():
        summary.update(run.log_checks(module, env, prefix, plan['label']))
        readout = m19.readout(module, plan['label'])
        summary.update(readout=readout, evidence=evidence(readout, v))
        (run.QA / plan['label'] / 'hr-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return status or int(not summary.get('evidence', {}).get('pass'))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
