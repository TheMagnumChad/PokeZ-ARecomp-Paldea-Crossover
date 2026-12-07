"""XW: timed fresh game-library builds for the build-time work (XW_build_fast2.md), one policy per run, with a host
that carries XW_gamebuild_fast.patch (C: the player's job rule for --build-game, compile-times.tsv, the generator's time)
and XW_gamebuild_tier.patch (A: LARECOMP_GAMEBUILD_TIER). Same inputs and environment as XW_build_giant_o1.py.
  policies:  stock      today's split (giants -O0 but the 2.0.0 hot list)
             giant-o1   every giant -O1                 (LARECOMP_GAMEBUILD_GIANT=0)
             o0         everything -O0                  (LARECOMP_GAMEBUILD_TIER=3)
             profile    the first-play tier             (LARECOMP_GAMEBUILD_TIER=1 + zahot.txt beside the host exe)
  XW_build_timing.py --host za-mh-NN --policy P [--profile ZAHOT.txt] [--check]
Output: private/build-time-<policy>/ (fresh; --resume is not offered: a timing run that ran out is re-run from scratch)
and timing.json: wall seconds, the builder's "generated ..." / "done in" lines, job count, per-object totals.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import XW_build_giant_o1 as G

ENV = {'stock': {}, 'giant-o1': {'LARECOMP_GAMEBUILD_GIANT': '0'}, 'o0': {'LARECOMP_GAMEBUILD_TIER': '3'},
       'profile': {'LARECOMP_GAMEBUILD_TIER': '1'}}


def main(argv):
    opts = dict(zip(argv[::2], argv[1::2])) if '--check' not in argv else dict(zip(argv[:-1][::2], argv[:-1][1::2]))
    label, policy = opts['--host'], opts['--policy']
    assert policy in ENV, policy
    hd = G.P / 'private' / label
    rec = json.loads((hd / 'receipt.json').read_text(encoding='utf-8'))
    exe, implib = hd / 'lasrecomp.exe', hd / 'lasrecomp.dll.a'
    assert rec.get('passed') is True and G.digest(exe) == rec['host_sha256'], f'{label}: no passed build'
    stock, _, _ = G.inputs()
    out = G.P / 'private' / f'build-time-{policy}'
    prof = Path(opts['--profile']) if '--profile' in opts else None
    assert (policy == 'profile') == bool(prof), '--profile goes with --policy profile'
    if prof:
        assert prof.read_text(encoding='ascii').startswith('ZAHOT1 '), 'not a ZAHOT1 profile'
    if '--check' in argv:
        assert not out.exists(), f'{out} exists'
        print('check ok:', label, policy, '->', out)
        return 0
    assert not out.exists(), f'{out} exists: a timing run starts fresh'
    settings = json.loads((G.REPO / 'crossover.local.json').read_text(encoding='utf-8-sig'))
    ucrt = Path(settings['za_ucrt']) / 'bin'
    app, game = out / 'host', out / 'data/extracted'
    app.mkdir(parents=True)
    (game / 'exefs').mkdir(parents=True)
    shutil.copyfile(exe, app / exe.name)
    shutil.copyfile(implib, app / implib.name)
    if prof:
        shutil.copyfile(prof, app / 'zahot.txt')
    for m in G.MODULES:
        shutil.copyfile(G.DATA / 'za/exefs' / m, game / 'exefs' / m)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(
        ('LARECOMP_', 'LUMIOSE_', 'LP_', 'TOTK_', 'GIT_CONFIG_', 'PYTHONPATH', 'PYTHONHOME'))}
    env.update(PATH=str(ucrt) + os.pathsep + env.get('PATH', ''), PYTHONPATH=settings['za_python_packages'],
               PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', PYTHONNOUSERSITE='1',
               GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0', GIT_CONFIG_COUNT='1',
               GIT_CONFIG_KEY_0='protocol.allow', GIT_CONFIG_VALUE_0='never',
               LARECOMP_DATA_ROOT=str(out / 'data'), LARECOMP_NO_UPDATE_CHECK='1', LARECOMP_NO_LAUNCHER='1',
               LARECOMP_CC=str(ucrt / 'clang.exe'), LARECOMP_GEN=sys.executable,
               LARECOMP_GEN_SCRIPT=str(G.REPO / 'tools/gen.py'), LARECOMP_GAMEBUILD_BACKGROUND='0', **ENV[policy])
    t0 = time.time()
    with (out / 'build.log').open('wb') as log:
        child = subprocess.run([str(app / exe.name), '--build-game', str(game)], cwd=G.REPO, env=env, stdout=log,
                               stderr=subprocess.STDOUT, timeout=3500, creationflags=subprocess.CREATE_NO_WINDOW)
    wall = time.time() - t0
    lines = [l for l in (out / 'data/logs/launcher.log').read_text(encoding='utf-8', errors='replace').splitlines()
             if '[gamebuild]' in l]
    tsv = game / '.gamebuild/compile-times.tsv'
    rows = [l.split('\t') for l in tsv.read_text(encoding='utf-8').splitlines()] if tsv.exists() else []
    timing = {'policy': policy, 'host': label, 'exit': child.returncode, 'wall_s': round(wall),
              'builder_lines': [l for l in lines if 'generated' in l or 'done in' in l or 'jobs' in l or 'tier' in l
                                or 'profile' in l or 'took' in l][:40],
              'objects': len(rows), 'compile_cpu_s': round(sum(float(r[2]) for r in rows)),
              'compile_cpu_s_o0': round(sum(float(r[2]) for r in rows if r[1] == '0')),
              'slowest': sorted(([float(r[2]), r[0]] for r in rows), reverse=True)[:8]}
    (out / 'timing.json').write_text(json.dumps(timing, indent=1), encoding='utf-8')
    print(json.dumps({k: timing[k] for k in ('policy', 'exit', 'wall_s', 'objects', 'compile_cpu_s')}), flush=True)
    return 0 if child.returncode == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
