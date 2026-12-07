"""MB (a): post-run pruner. The lead runs it AFTER reviewing results.
Keeps (always): root files of the run (receipt.json, game.log, settings...), data/logs, data/build/frames, data/za/build/frames,
data/za/logs. Deletes: data/mods, data/za/mods, all other data/**, save/, data-home/ of QA runs older than N days.
Never touches: labels in qa-protected.txt, labels named in .pc-work/*.py|json|md or held*/queue* lists (they are inputs of later
builds), anything --keep names, runs newer than --days. Dry run by default; refuses --execute while a native test is active.
Usage: python -B MB_prune_runs.py [--days 2] [--labels a,b] [--keep x,y] [--sizes] [--execute]
  --labels   only these labels (default: every run under unified-za-qa older than --days)
  --sizes    also count bytes (walks the trees: heavy, do not use while the PC is being used)"""
import os, sys, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from MB_common import *
ap = argparse.ArgumentParser(); ap.add_argument('--days', type=float, default=2); ap.add_argument('--labels'); ap.add_argument('--keep')
ap.add_argument('--sizes', action='store_true'); ap.add_argument('--execute', action='store_true'); A = ap.parse_args()
require_idle(A.execute); log = logger('mb-prune-runs.log')
KEEP = ['data/logs', 'data/build/frames', 'data/za/build/frames', 'data/za/logs']
def age_days(run):
    m = os.stat(run).st_mtime
    for f in ('game.log', 'receipt.json'):
        try: m = max(m, os.stat(run + '/' + f).st_mtime)
        except OSError: pass
    return (time.time() - m) / 86400
def prune(path, rel, ex):
    n = 0
    for e in list(os.scandir(path)):
        r = rel + '/' + e.name
        if r in KEEP: continue
        if any(k.startswith(r + '/') for k in KEEP) and e.is_dir(follow_symlinks=False) and not e.is_junction():
            n += prune(e.path, r, ex)
            if ex:
                try: os.rmdir(e.path)
                except OSError: pass
            continue
        n += rm_tree(e.path, ex, log) if (ex or A.sizes) else 0
    return n
labels = [l for l in os.listdir(QA) if os.path.isdir(QA + l) and not l.startswith('_')]
if A.labels: labels = [l for l in A.labels.split(',') if l]
prot = protected_labels(labels)
for k in (A.keep.split(',') if A.keep else []): prot[k] = '--keep'
tot = nskip = ndo = 0
for l in sorted(labels):
    run = QA + l
    if l in prot: nskip += 1; continue
    if not os.path.isdir(run): continue
    if age_days(run) <= A.days: log('SKIP recent: ' + l); continue
    subs = [s for s in ('data', 'save', 'data-home') if os.path.isdir(run + '/' + s)]
    if not subs: continue
    b = 0
    for s in subs: b += prune(run + '/data', 'data', A.execute) if s == 'data' else (rm_tree(run + '/' + s, A.execute, log) if (A.execute or A.sizes) else 0)
    tot += b; ndo += 1
    log(('PRUNED ' if A.execute else 'WOULD PRUNE ') + l + (' %.2f GB' % (b / 2**30) if (A.execute or A.sizes) else ' (' + ','.join(subs) + ')'))
log('%s: %d runs, %d protected/skipped, %.1f GB logical' % ('EXECUTED' if A.execute else 'DRY RUN', ndo, nskip, tot / 2**30))
