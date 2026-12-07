"""XT round 33: run an XT builder unchanged with its fixed paths keyed per game copy (XW fix list: outputs need {ws}).
XT's builders read and write fixed names (private/<name>, temp/xt/<file>). Install steps run one at a time (inferred
from W21's serial runner), so this wrapper maps fixed <-> keyed around one run:
  --in  FIXED=KEYED    before: FIXED must be absent; link it to KEYED (directory junction / file hard link);
                       after: the link is removed (KEYED untouched)
  --out FIXED=KEYED    after a successful run: move FIXED to KEYED (same drive rename; KEYED must be absent)
  --scratch GLOB       intermediates the builder writes and REUSES when present (pool files): before, existing
                       matches move to private/xt/_scratch-held/<stamp>/ (kept, never deleted); after, the run's
                       matches move into --scratch-to DIR (keyed), so the next copy regenerates its own
Paths: 'temp:<rel>' = D:/Games/Paldea/temp/<rel>; anything else is relative to the private root.
  XT_ws_step.py [--in A=B]... [--out A=B]... [--scratch G]... [--scratch-to DIR] -- SCRIPT.py [ARGS...]
"""
import os, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
TEMP = Path('D:/Games/Paldea/temp')


def path(p):
    return TEMP / p[5:] if p.startswith('temp:') else PRIV / p


def link(fixed, keyed):
    assert not fixed.exists() and not fixed.is_symlink(), f'{fixed} exists: refusing to shadow it'
    assert keyed.exists(), f'{keyed} missing (run the producing step for this copy first)'
    fixed.parent.mkdir(parents=True, exist_ok=True)
    if keyed.is_dir():
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(fixed), str(keyed)], check=True, capture_output=True)
    else:
        os.link(keyed, fixed)


def unlink(fixed):
    if fixed.is_dir():
        os.rmdir(fixed)            # removes the junction only
    elif fixed.exists():
        fixed.unlink()


def main(argv):
    i = argv.index('--')
    opts, cmd = argv[:i], argv[i + 1:]
    ins, outs, scratch, to = [], [], [], None
    for k, v in zip(opts[::2], opts[1::2]):
        if k in ('--in', '--out'):
            a, b = v.split('=', 1)
            (ins if k == '--in' else outs).append((path(a), path(b)))
        elif k == '--scratch':
            scratch.append(v)
        elif k == '--scratch-to':
            to = path(v)
    for fixed, keyed in outs:
        assert not keyed.exists(), f'{keyed} exists (built already for this copy)'
    held = PRIV / 'xt/_scratch-held' / time.strftime('%Y%m%d-%H%M%S')
    for g in scratch:
        base = path(g)
        for p in base.parent.glob(base.name):
            held.mkdir(parents=True, exist_ok=True)
            shutil.move(str(p), held / p.name)
    done = []
    try:
        for fixed, keyed in ins:
            link(fixed, keyed)
            done.append(fixed)
        r = subprocess.run([sys.executable, '-B', str(HERE / cmd[0]), *cmd[1:]], cwd=HERE)
    finally:
        for fixed in done:
            unlink(fixed)
    if r.returncode:
        sys.exit(r.returncode)
    for fixed, keyed in outs:
        keyed.parent.mkdir(parents=True, exist_ok=True)
        os.replace(fixed, keyed)
    if scratch and to:
        to.mkdir(parents=True, exist_ok=True)
        for g in scratch:
            base = path(g)
            for p in base.parent.glob(base.name):
                shutil.move(str(p), to / p.name)
    print('ws step done:', cmd[0], '; outputs', [str(k) for _, k in outs])


if __name__ == '__main__':
    main(sys.argv[1:])
