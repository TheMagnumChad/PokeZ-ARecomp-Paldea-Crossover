"""Run one W9T mh-06 qualification control under the lead's native slot."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re

import MH_module_run as run
import W9T_tera_save as save

START = 'LARECOMP_W9T_TERA_QA_FRAME'
HEAL = 'LARECOMP_W9T_TERA_QA_HEAL_FRAME'


def sidecar(label, main, charged):
    folder = run.PRIVATE / 'w9/tera/mh-06'
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f'{label}.w9t'
    run.require(folder.resolve(strict=True) == folder, 'Expected private D: sidecar directory')
    digest = sha256(main).hexdigest()
    with path.open('x', encoding='ascii', newline='\n') as output:
        output.write(save.render(1, digest, None, True, [], charge=charged))
    return {'LARECOMP_W9T_TERA_FILE': path.as_posix(), 'LARECOMP_W9T_TERA_MAIN': digest}


def verify_heal(out):
    from CH_save import verify

    fixture = json.loads((out / 'CH_fixture.json').read_bytes())
    healing = verify(out, fixture)
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
    recharge = re.findall(r'^\[w9t\] orb (\d+) recharged\b', log, re.M)
    return {**healing, 'recharge_frames': [int(frame) for frame in recharge],
            'readback_passed': healing['hp_recovered'] and len(recharge) == 1}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('plan_file', type=Path)
    args = parser.parse_args()
    plan = json.loads(args.plan_file.read_bytes())
    label = plan['label']
    run.require(re.fullmatch(r'(?:w9t3-(?:wz1|heal)|w9t-trace-wz1)-[0-9]{2}', label),
                'Expected a fresh W9T stage-3 QA label')
    out = run.QA / label
    run.require(not out.exists(), f'{label} already used')
    run.HOST_DIR, run.HOST_JOB = 'za-mh-06', 'mh-06'
    run.VALUES['LARECOMP_W9T_TERA'] = {'observe', 'trace', 'tera'}
    module, env, prefix = run.module_of(plan)
    trace = label.startswith('w9t-trace-wz1-')
    healing = label.startswith('w9t3-heal-')
    switch = 'LARECOMP_W9T_TERA'
    mode, hooks = ('trace', 21) if trace else ('tera', 13)
    expected_envs = {switch} if trace else {switch, 'LARECOMP_W9T_TERA_TYPE', HEAL if healing else START}
    run.require(module.key == 'w9t' and env.get(switch) == mode and set(env) == expected_envs,
                'Expected only the W9T mode and its qualification inputs')
    if healing:
        run.require(plan.get('supplied_save_seed') == 'lumiose-open-01', 'Expected the private CH wounded-party fixture')
    else:
        run.require(plan.get('qa_save_seed') == 'stock-wild-target-01' and
                    plan.get('w9_boss_ingredient') == 'paldea-wz1-fight-qa',
                    'Expected the stock-seeded Wild Zone 1 Garchomp fight')
    if args.check:
        return run.check([args.plan_file])
    run.require(run.host_pin() is not None, 'Build and smoke mh-06 first')
    if trace:
        runner = run.runner(env)
    elif healing:
        import CH_services as ch
        from CH_save import SEED, signed_damage

        proof = json.loads(ch.PROOF.read_bytes())
        run.require(proof.get('exit_code') == 0 and all(proof.get(key) is True for key in
                    ('known_host_and_game_library', 'game_render_series_complete')),
                    'Los Platos requires the closed W6C NPC proof and lead visual confirmation')
        root = ch.stage_location(plan['ch_ingredient']['stage'])
        expected = ch.control(root)
        run.require(plan['ch_ingredient'] == expected['ch_ingredient'] and plan['input'] == expected['input'],
                    'CH placement or interaction route changed')
        wounded, _ = signed_damage(SEED.read_bytes())
        env.update(sidecar(label, wounded, charged=False))
        runner = run.runner(env)
        runner['LAYERS']['ch_ingredient'] = 'CH_services'
        ch.LABEL = label
    else:
        main_save = run.QA / plan['qa_save_seed'] / 'save/save_0/main'
        env.update(sidecar(label, main_save.read_bytes(), charged=True))
        runner = run.runner(env)
    status = runner['main'](args.plan_file)
    if status:
        return status
    summary = run.log_checks(module, env, prefix, label)
    run.require(all(line.startswith(f'{prefix} installed 1 mode={mode} ') and line.endswith(f' hooks={hooks}')
                    for line in summary['installed']), f'Expected all {hooks} W9T {mode} hooks to install')
    if trace:
        print(json.dumps(summary))
        return 0
    if healing:
        fixture = json.loads((out / 'CH_fixture.json').read_bytes())
        run.require(fixture['fixture_sha256'] == env['LARECOMP_W9T_TERA_MAIN'], 'fixture and companion disagree')
        summary['heal'] = verify_heal(out)
    else:
        log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
        summary['wild'] = {'activated': bool(re.search(r'^\[w9t\] tera \d+ on\b', log, re.M)),
                           'defense_read': bool(re.search(r'^\[w9t\] defense ', log, re.M)),
                           'damage_and_visual_review': 'pending'}
    (out / 'w9t-stage3.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary))
    return int(not (summary['heal']['readback_passed'] if healing else
                   summary['wild']['activated'] and summary['wild']['defense_read']))


if __name__ == '__main__':
    raise SystemExit(main())
