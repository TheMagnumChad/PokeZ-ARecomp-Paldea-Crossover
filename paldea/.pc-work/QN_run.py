"""Static --check, or one lead-owned KD battle replay on za-mh-29 with moves-07."""
import json
from pathlib import Path
import re
import sys

import KD_run as kd


def inspect_plan(path):
    plan = json.loads(path.read_bytes())
    case = plan['qn_case']
    label = plan['label']
    kd.require(label == f"kd-{case['name']}-a01" and path.name == f'QN_{label}.json',
               'unexpected QN plan name')
    kd.PLANS = {label: path.name}
    kd.MOVES = tuple(case['moves'])
    kd.use_stage()
    kd.check_plan(path)
    return plan, case


def effect_frames(log, case):
    move = case['moves'][0]
    name = case['name']
    if name == 'magic-powder':
        if not re.search(r'^\[kd\] alias .*\bmove=750\b.*\bcase=571 aliased', log, re.M):
            return []
        return [int(frame) for frame, target in re.findall(
            r'^\[kd\] pending (\d+) move=750\(magic-powder\) user=\d+ target=(\d+) state=5\b', log, re.M)
            if re.search(rf'^\[kd\] redirect move=750 id={target} add=\d+ change=13 ok=1$', log, re.M)]
    if name == 'reflect-type':
        if not re.search(r'^\[kd\] alias .*\bmove=513\b.*\bcase=160 aliased', log, re.M):
            return []
        armed = set(re.findall(r'^\[kd\] reflect user=(\d+) target=(\d+) triple=(\d+/\d+/\d+) armed$', log, re.M))
        return [int(frame) for frame, user, target, triple in re.findall(
            r'^\[kd\] pending (\d+) move=513\(reflect-type\) user=(\d+) target=(\d+) state=5 triple=(\d+/\d+/\d+)$',
            log, re.M) if (user, target, triple) in armed and set(triple.split('/')[:2]) == {'4', '15'}]

    guards = re.findall(
        rf'^\[kd\] guard (\d+) move={move}\({name}\) user=(\d+) as-protect state=5 until=(\d+)$', log, re.M)
    contacts = re.findall(
        rf'^\[kd\] contact (\d+) attacker=(\d+) move=\d+ guarder=(\d+) guard={name} state=-?\d+ rider=ran/5$',
        log, re.M)
    return [int(frame) for frame, attacker, guarder in contacts if attacker != guarder and any(
        user == guarder and int(start) <= int(frame) <= int(end) for start, user, end in guards)]


def run(path, plan, case):
    import MH_module_run as mh

    label, env = kd.check_plan(path)
    mh.HOST_DIR, mh.HOST_JOB = kd.HOST_DIR, kd.HOST_JOB
    kd.require(mh.host_pin() is not None, 'Build and smoke mh-29 first')
    runner = mh.runner(env)
    runner['LAYERS']['w20h_ingredient'] = 'W20H_run'
    status = runner['main'](path)
    if status:
        return status

    output = mh.QA / label
    log = (output / 'game.log').read_text(encoding='utf-8', errors='replace')
    installed = ('on', '6') in kd.INSTALL.findall(log) and '[kd] claim-missing' not in log
    frames = effect_frames(log, case)
    capture_dir = output / 'data/build/frames'
    captures = {frame: f'data/build/frames/frame_{frame:05}.png' for frame in plan['capture_frames']
                if (capture_dir / f'frame_{frame:05}.png').is_file()}
    evidence = [filename for frame, filename in captures.items()
                if any(0 <= frame - effect <= 220 for effect in frames)]
    summary = dict(label=label, host=kd.HOST_DIR, install_passed=installed, effect_frames=frames,
                   captures=list(captures.values()), effect_captures=evidence,
                   visual_check=case['visual_check'], visual_review='pending',
                   log_and_capture_passed=bool(installed and frames and evidence))
    (output / 'qn-run.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary))
    return int(not summary['log_and_capture_passed'])


if __name__ == '__main__':
    paths = sorted(Path(__file__).resolve().parent.glob('QN_kd-*-a01.json'))
    args = sys.argv[1:]
    if args == ['--check']:
        kd.require(len(paths) == 5, 'expected five QN plans')
        stage, _ = kd.stage1.stage_files()
        moves_in_stage = set(stage['moves06']['new'])
        for path in paths:
            plan, case = inspect_plan(path)
            kd.require(case['moves'][0] in moves_in_stage, 'test move missing from moves-07')
            party, _ = kd.stage1.ingredient(plan['w20h_ingredient'])
            kd.stage1.battle_save(kd.stage1.PARTIES[party])  # verifies all four move IDs in the signed seed
            print(f"{plan['label']}: seed move readback OK ({case['moves']})")
    elif len(args) == 1:
        path = Path(args[0])
        raise SystemExit(run(path, *inspect_plan(path)))
    else:
        raise SystemExit(__doc__)
