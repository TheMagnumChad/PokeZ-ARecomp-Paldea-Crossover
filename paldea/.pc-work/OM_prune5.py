"""OM: lead-approved prune of NP's 5 bisect-run labels (they are 'protected' only because their own spec/driver scripts name them,
which MB_prune_runs cannot tell apart from inputs) + the stale p1_wrlv stage. Dry run by default; --execute refuses while a native test runs.
Same keep-set as MB_prune_runs (receipt/game.log/frames/logs). Usage: python -B OM_prune5.py [--stale] [--execute]"""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from MB_common import *
ap = argparse.ArgumentParser(); ap.add_argument('--stale', action='store_true'); ap.add_argument('--execute', action='store_true'); A = ap.parse_args()
require_idle(A.execute); log = logger('om-prune5.log')
LAB = ['bd-poco-v04', 'w4-ab08-noanv-a01', 'w4-al-tt08-no-col-01', 'w4-tb08-nohs-a01', 'w9-absol-cv359-08']
KEEP = ['data/logs', 'data/build/frames', 'data/za/build/frames', 'data/za/logs']
STALE = PRIV + 'claude2/w4-staging/p1_wrlv.stale-20261202'
def prune(path, rel):
    n = 0
    for e in list(os.scandir(path)):
        r = rel + '/' + e.name
        if r in KEEP: continue
        if any(k.startswith(r + '/') for k in KEEP) and e.is_dir(follow_symlinks=False) and not e.is_junction():
            n += prune(e.path, r)
            if A.execute:
                try: os.rmdir(e.path)
                except OSError: pass
            continue
        n += rm_tree(e.path, A.execute, log)
    return n
for l in LAB:
    run = QA + l; b = 0
    if not os.path.isdir(run): log('missing ' + l); continue
    if os.path.isdir(run + '/data'): b += prune(run + '/data', 'data')
    for s in ('save', 'data-home'):
        if os.path.isdir(run + '/' + s): b += rm_tree(run + '/' + s, A.execute, log)
    log(('PRUNED ' if A.execute else 'WOULD PRUNE ') + l + ' %.2f GB logical' % (b / 2**30))
if A.stale and os.path.isdir(STALE):
    b = rm_tree(STALE, A.execute, log); log(('REMOVED ' if A.execute else 'WOULD REMOVE ') + STALE + ' %.2f GB logical' % (b / 2**30))
