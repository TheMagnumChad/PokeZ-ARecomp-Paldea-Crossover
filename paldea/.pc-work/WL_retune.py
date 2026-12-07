"""WL: turn a VP-converted spec (vp4/<label>-shared-spec.json) into a fast-fail variant in D:/Games/Paldea/temp/wl/.
  WL_retune.py SHARED_SPEC [--early-exit REGEX AFTER_FRAMES]
Adds WF_fast control keys (fail_fast_boot_s 300, stall_s 180; early_exit only when given a result-line regex) to a COPY of
the plan, hard-links the proven overlay stage as wl-<label> and re-keys its control sha (the added keys change no mounted
file), and writes <label>-wl-spec.json with env VP_SHARED=wl-<label>. Nothing under the original overlay/plan changes.
"""
import hashlib, json, os, shutil, sys
from pathlib import Path
STORE = Path('D:/Games/Paldea/pc-agent-20261114/private/vp-overlays')
OUT = Path('D:/Games/Paldea/temp/wl')
RUNS = Path('D:/Games/Paldea/pc-agent-20261114/private/runs')


def retune(spec_path, early=None):
    spec = json.loads(Path(spec_path).read_bytes())
    name = spec['env']['VP_SHARED']
    plan_p = Path(spec['command'][-1])
    ctl = json.loads(plan_p.read_bytes())
    ov = json.loads((STORE / name / 'overlay.json').read_bytes())
    assert ov['key']['control_sha256'] == hashlib.sha256(plan_p.read_bytes()).hexdigest(), 'overlay key != plan bytes'
    label = f'wl-{name}'[:40]
    assert not (RUNS / spec['label']).exists() and not (STORE / label).exists(), 'label/stage already used'
    ctl.update(fail_fast_boot_s=300, stall_s=180)
    if early:
        ctl['early_exit'] = {'log': early[0], 'after_frames': int(early[1])}
    new_plan = OUT / f'{name}-wl-plan.json'
    new_plan.write_text(json.dumps(ctl, indent=1), encoding='utf-8')
    shutil.copytree(STORE / name, STORE / label, copy_function=os.link)
    ov['name'] = label
    ov['key']['control_sha256'] = hashlib.sha256(new_plan.read_bytes()).hexdigest()
    (STORE / label / 'overlay.json').unlink()          # was a hard link to the original: write a new file
    (STORE / label / 'overlay.json').write_text(json.dumps(ov), encoding='utf-8')
    new = dict(spec, env=dict(spec['env'], VP_SHARED=label), command=spec['command'][:-1] + [new_plan.as_posix()])
    out = OUT / f'{name}-wl-spec.json'
    out.write_text(json.dumps(new, indent=1), encoding='utf-8')
    return out


if __name__ == '__main__':
    e = sys.argv.index('--early-exit') if '--early-exit' in sys.argv else None
    print(retune(sys.argv[1], sys.argv[e + 1:e + 3] if e else None))
