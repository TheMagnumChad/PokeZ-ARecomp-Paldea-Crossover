"""XW: the W12 Pokemon port split over several workers and merged into one mod (new file; W12_port.py unchanged).
W12_port.py already takes `--only <ids>` and W12_MOD=<folder> (its own mod folder and port report), so a worker is
  W12_MOD=w12-xw-part-<k> <W12_env.PYTHON> -B W12_port.py --only <contiguous chunk of the sorted species ids>
(the toolkit port is pure Python, not Blender; one process per worker, chunks in species order = the serial order).
  XW_w12_merge.py plan <workers> <id,id,...>        prints the worker commands (dry; nothing runs)
  XW_w12_merge.py merge <out mod> <part mod>...     merges the part mods (run with W12_env.PYTHON)
  XW_w12_merge.py port <out mod> <id,id,...>        the whole step: XW_W12_WORKERS workers (default 4) at once, the
                                                    merge, then W12_mount.seal(<out mod>) (what W12_build_02 reads)
NOTE: no W21 step runs W12_port.py today: w12-pokemon (W12_build_02) only copies an existing sealed w12-sv-pokemon,
so an install into an empty private root stops there. `port` is that missing base step.
Merge rule, per file below romfs/:
  - written by one part: hard-linked (a different folder on D: falls back to a copy);
  - written by several with identical bytes: kept once (identity asserted, as for the world tiles);
  - different bytes: must be a toolkit table (pm.load/pm.save, one list of rows). Each part's rows must be the game's
    rows with some rows changed plus rows appended at the end. Changed rows are taken from the part that changed them
    (two parts changing one row differently = refused), appended rows follow in part order (= species order).
    Any other shape is refused: run that chunk serially instead.
Then the two whole-mod passes W12_port runs after its loop: restore_evolutions (evolutions to species ported by
another worker) and FP_w12.recover (textures). Proof of "same bytes as one serial port" (slot, not run): port 4
species with an evolution pair serially into W12_MOD=w12-xw-serial and as 2 workers x 2 + merge into w12-xw-merged,
then compare the two folders' file hashes; until that passes this stays opt-in.
"""
import json
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def chunks(ids, workers):
    ids = sorted(ids)
    n = max(1, -(-len(ids) // max(1, workers)))
    return [ids[i:i + n] for i in range(0, len(ids), n)]


def merge_rows(base, parts):
    """base: the game's rows; parts: each part's rows (in part order). Returns the merged rows or raises."""
    key = lambda r: json.dumps(r, sort_keys=True)
    out, owner = list(base), {}
    tail = []
    for k, rows in enumerate(parts):
        if len(rows) < len(base):
            raise ValueError('a part removed rows')
        for i, (b, r) in enumerate(zip(base, rows)):
            if key(r) != key(b):
                if i in owner and key(out[i]) != key(r):
                    raise ValueError(f'row {i} changed differently by parts {owner[i]} and {k}')
                out[i], owner[i] = r, k
        tail += rows[len(base):]
    return out + tail


def plan(workers, ids):
    import W12_env
    for k, chunk in enumerate(chunks(ids, workers)):
        print(json.dumps({'env': {'W12_MOD': f'w12-xw-part-{k}'},
                          'argv': [str(W12_env.PYTHON), '-B', 'W12_port.py', '--only', ','.join(map(str, chunk))]}))


def merge(out_name, part_names):
    import W12_port as P
    pm, zm = P.pm, P.zm
    parts = [P.PRIVATE / 'mods' / n for n in part_names]
    out = P.PRIVATE / 'mods' / out_name
    if out.exists():
        raise SystemExit(f'{out} exists')
    mod = zm.Mod(str(out))
    mod.info.update(name=out_name, author='W12 batch (private, merged)', version='0.1',
                    description='Scarlet/Violet species in free Z-A slots (private test build)')
    mod.save()
    files = {}
    for k, part in enumerate(parts):
        for f in (part / 'romfs').rglob('*'):
            if f.is_file():
                files.setdefault(f.relative_to(part / 'romfs').as_posix(), []).append((k, f))
    tables = 0
    for rel, got in sorted(files.items()):
        target = Path(mod.path_for(rel))
        target.parent.mkdir(parents=True, exist_ok=True)
        bodies = {f.read_bytes() for _, f in got} if len(got) > 1 else None
        if bodies is None or len(bodies) == 1:
            try:
                os.link(got[0][1], target)
            except OSError:
                shutil.copyfile(got[0][1], target)
            continue
        base, sch = pm.load(P.ROOT, None, rel)
        rows = [pm._rows(pm.load(P.ROOT, zm.Mod(str(parts[k])), rel)[0]) for k, _ in got]
        merged = dict(base)
        name = next(n for n, v in base.items() if isinstance(v, list))
        merged[name] = merge_rows(base[name], rows)
        pm.save(mod, rel, merged, sch)
        tables += 1
    report = {}
    for part in part_names:
        rp = P.PRIVATE / ('port-report-%s.json' % part)
        report.update(json.loads(rp.read_text(encoding='utf-8')))
    (P.PRIVATE / ('port-report-%s.json' % out_name)).write_text(json.dumps(report, indent=1, ensure_ascii=False),
                                                                encoding='utf-8')
    ported = {int(k) for k, e in report.items() if e['ok']}
    evo = P.restore_evolutions(mod, ported) if ported else 0
    if ported:
        from FP_w12 import recover
        recover(out / 'romfs', out / 'romfs')
    print(json.dumps({'files': len(files), 'tables_merged': tables, 'ported_ok': len(ported), 'evolutions_restored': evo}))


def port(out_name, ids):
    import subprocess
    import W12_env
    import W12_mount
    workers = int(os.environ.get('XW_W12_WORKERS', '4'))
    names, procs = [], []
    for k, chunk in enumerate(chunks(ids, workers)):
        names.append(f'w12-xw-part-{k}')
        procs.append(subprocess.Popen([str(W12_env.PYTHON), '-B', 'W12_port.py', '--only', ','.join(map(str, chunk))],
                                      cwd=HERE, env=dict(os.environ, W12_MOD=names[-1])))
    if any(p.wait() for p in procs):
        raise SystemExit('a W12 worker failed')
    subprocess.run([str(W12_env.PYTHON), '-B', __file__, 'merge', out_name, *names], cwd=HERE, check=True)
    print(json.dumps(W12_mount.seal(out_name)))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['plan']:
        plan(int(a[1]), [int(x) for x in a[2].split(',')])
    elif a[:1] == ['port']:
        port(a[1], [int(x) for x in a[2].split(',')])
    elif a[:1] == ['merge']:
        merge(a[1], a[2:])
    else:
        raise SystemExit(__doc__)
