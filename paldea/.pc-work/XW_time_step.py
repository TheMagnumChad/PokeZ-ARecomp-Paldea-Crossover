"""XW r35: time one install step on this PC the way the install runs it, writing nothing the install owns (slot job).
Writes only D:/Games/Paldea/temp/xw/timing/<step>.json ({'step_s': wall seconds, ...}), a scratch folder
D:/Games/Paldea/temp/xw/timing/scratch-<step> and, where a generator has no output argument, private folders and files
with XW names (listed in MADE, deleted at the end). Never a sealed stage, layer, receipt or another job's run folder.
  XW_time_step.py [--dry] <step>     (--dry: print the resolved argv only)   steps: xu-terrain-first xa-nav-set1 xa-roomnav-rooms vt-trainers-compass
                                    vt-items-compass vt-gifts-allver w12-pokemon
argv steps: the merged plan's build argv, expanded by W21_install.expand on this PC's fixture inputs (Violet, the
step's profile), with every resolved output path rewritten to the scratch folder and XA's member cache moved to a cold
XW workspace (--ws xw-time-<step>/: the player starts with no cache). Special cases:
  xu-terrain-first  XU_owned.terrain_first(...) with compare-terrain's reference inputs, out_root = scratch, then the
                    scratch hashed against private/xu-terrain-col-02 (XU's own compare-terrain writes temp/xu: not ours)
  w12-pokemon       W12_build_02.main with its module paths pointed at mod w12-xw-time-02 (copy, Blender forms,
                    icons, seal: the 225 s bound), log and receipt in the scratch folder; the qb-textures --ensure
                    half is timed only if its layer is missing (otherwise reported as skipped)
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
TIMING = Path('D:/Games/Paldea/temp/xw/timing')
PLAN = Path('D:/Games/Paldea/temp/xw/merged-plan.json')
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
DRY = '--dry' in sys.argv   # print the resolved argv only (static; nothing runs or is written)
STEPS = ('xu-terrain-first', 'xa-nav-set1', 'xa-roomnav-rooms', 'vt-trainers-compass', 'vt-items-compass',
         'vt-gifts-allver', 'w12-pokemon')


def tree(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file()}


def argv_steps(sid, step, scratch, made):
    import W21_install as W
    inp = W.Inputs(edition='violet', fixture=True, compass='compass' in sid, partial=False)
    outs = [W.expand_one(o['path'] if o['path'].startswith('{private}') else '{private}/' + o['path'], inp, '')
            for o in step.get('outputs') or []]
    runs = []
    for k, argv in enumerate(W.commands(step['build'], inp, step)):
        new = []
        for a in argv:
            for i, o in enumerate(outs):
                if o and o in a:
                    a = a.replace(o, (scratch / f'out{i}').as_posix())
            new.append(a)
        if new[:1] == ['XA_install_run.py']:
            new[2] = f'xw-time-{sid}/'
            made.append(PRIVATE / 'xa' / f'xw-time-{sid}')
        if new[:1] == ['VT7_bj_allver.py']:   # (its patched BJ copy goes to temp/vt/vt7-bj, VT's folder: ours instead)
            new = ['-c', 'import sys, VT7_bj_allver as V; from pathlib import Path; V.WORK = Path(sys.argv[1]); '
                   'V.main(sys.argv[2:])', (scratch / 'vt7-bj').as_posix(), *new[1:]]
        runs.append(new)
    if DRY:
        return {'runs': [{'argv': a} for a in runs], 'ok': True, 'step_s': None, 'made': [str(m) for m in made]}
    env = {**os.environ, **W.step_env(step), 'PYTHONIOENCODING': 'utf-8'}
    rows = []
    for argv in runs:
        t0 = time.monotonic()
        p = subprocess.run([sys.executable, '-B', *argv], cwd=HERE, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        rows.append({'argv': argv, 'wall_s': round(time.monotonic() - t0, 1), 'rc': p.returncode,
                     'tail': (p.stdout[-600:] + p.stderr[-900:]) if p.returncode else p.stdout[-300:]})
        if p.returncode:
            break
    return {'runs': rows, 'ok': all(r['rc'] == 0 for r in rows), 'step_s': round(sum(r['wall_s'] for r in rows), 1)}


def terrain(scratch):
    import XU_owned as U
    t0 = time.monotonic()
    out = U.terrain_first(U.install_base(), PRIVATE / 'vy-overlay/romfs', Path('D:/Games/Paldea/temp/vy'), scratch)
    wall = round(time.monotonic() - t0, 1)
    a, b = tree(out / 'xu-terrain-col-02' / 'romfs'), tree(PRIVATE / 'xu-terrain-col-02' / 'romfs')
    return {'step_s': wall, 'ok': True, 'terrain_col_vs_reference': {'files': len(a), 'identical': a == b,
            'differing': sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))[:20]}}


def w12_02(scratch, made):
    import W12_build_02 as B
    name = 'w12-xw-time-02'
    B.NAME, B.DST = name, B.PRIVATE / 'mods' / name
    B.COPIED, B.FORMS_STARTED = B.DST / '.copy-done', B.DST / '.forms-started'
    B.FORMS_REPORT = B.PRIVATE / f'species-remap-forms-{name}.json'
    B.LOG = scratch / 'build-02.log'
    real_private = B.PRIVATE
    made += [B.DST, B.FORMS_REPORT, real_private / f'port-report-{name}.json']
    if B.DST.exists():
        raise SystemExit(f'{B.DST} exists (a crashed timing run): remove it first')
    B.PRIVATE = scratch                     # (main writes build-02-receipt.json under PRIVATE: the scratch copy)
    t0 = time.monotonic()
    B.main(['W12_build_02.py'])
    wall = round(time.monotonic() - t0, 1)
    phases = [l for l in (scratch / 'build-02.log').read_text(encoding='utf-8').splitlines()
              if l[:4].isdigit() and (' run ' in l or 'done' in l or 'sealed' in l)]
    qb = PRIVATE / 'w12/mods/w12-sv-pokemon-qb-textures-01'
    return {'step_s': wall, 'ok': True, 'phases': phases[-10:],
            'qb_textures_ensure': 'skipped (layer present: --ensure is a no-op)' if qb.is_dir() else 'not timed: layer missing'}


def main(sid):
    if sid not in STEPS:
        raise SystemExit(__doc__)
    step = json.loads(PLAN.read_text(encoding='utf-8'))['steps'][sid]
    if DRY:
        if sid in ('xu-terrain-first', 'w12-pokemon'):
            return print(sid, 'special case (see the docstring)')
        return print(json.dumps(argv_steps(sid, step, TIMING / f'scratch-{sid}', []), indent=1))
    scratch, made = TIMING / f'scratch-{sid}', []
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)
    t0 = time.monotonic()
    try:
        if sid == 'xu-terrain-first':
            res = terrain(scratch)
        elif sid == 'w12-pokemon':
            res = w12_02(scratch, made)
        else:
            res = argv_steps(sid, step, scratch, made)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
        for p in made:   # XW-named private paths this job created (real folders, no links inside)
            if p.is_dir() and not p.is_junction():
                shutil.rmtree(p, ignore_errors=True)
            elif p.is_file():
                p.unlink()
    res = {'step': sid, 'plan_estimate_s': step.get('est_seconds'), 'job_wall_s': round(time.monotonic() - t0, 1),
           **res}
    TIMING.mkdir(parents=True, exist_ok=True)
    (TIMING / f'{sid}.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('step', 'step_s', 'ok', 'plan_estimate_s')}))
    if not res['ok']:
        raise SystemExit(1)


if __name__ == '__main__':
    main(next((a for a in sys.argv[1:] if a != '--dry'), ''))
