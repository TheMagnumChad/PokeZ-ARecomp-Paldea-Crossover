"""MB (b): superseded stage revisions. Groups sibling stage folders into families (same parent, same stem, same tail:
w20/moves-03c..07, GK/w12p-gk-01..03, w12/mods/w12p-trainer-packs-01..02, w24/chars3*, chatgpt/*/tm-01..04, private/za-mh-NN, kn-NN),
marks the highest revision of each family as CURRENT and every lower one as superseded, and lists for each what still references it
(a token equal to the folder name in .pc-work/*.py|json|md or held*/queue* lists, ignoring files whose own name contains it).
A superseded revision with zero references is prunable; one with references is kept (the lead decides by hand).
Usage: python -B MB_stage_revs.py                 (list, no sizes: light)
       python -B MB_stage_revs.py --sizes         (adds logical size per folder; heavy)
       python -B MB_stage_revs.py --family moves  (filter by substring)
       python -B MB_stage_revs.py --execute       (delete prunable ones; refuses during a native test)
Conservative: a name seen under two parents (tm-01 in HU and IJ) counts references for either; family tails differ -> separate
families (za-mh-17 vs za-mh-17-s); chars3 vs chars3h are one family (stem 'chars', letter suffix ranks higher): REVIEW those by hand."""
import os, re, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from MB_common import *
ap = argparse.ArgumentParser()
ap.add_argument('--sizes', action='store_true'); ap.add_argument('--family'); ap.add_argument('--execute', action='store_true')
A = ap.parse_args(); require_idle(A.execute); log = logger('mb-stage-revs.log')
RX = re.compile(r'^(?P<stem>.*?)(?P<num>\d+)(?P<let>[a-z]?)(?P<tail>(?:-[A-Za-z0-9]+)*)$')
SKIP_TOP = ('unified-za-qa',)
parents = [PRIV]
for sub in ('w20', 'w24', 'w12', 'w12/mods', 'GK'):
    if os.path.isdir(PRIV + sub):
        parents.append(PRIV + sub + '/')
if os.path.isdir(PRIV + 'chatgpt'):
    parents += [PRIV + 'chatgpt/' + d + '/' for d in os.listdir(PRIV + 'chatgpt') if os.path.isdir(PRIV + 'chatgpt/' + d)]
fam = {}
for par in parents:
    try:
        ents = [e for e in os.scandir(par) if e.is_dir(follow_symlinks=False) and not e.is_junction() and e.name not in SKIP_TOP]
    except OSError:
        continue
    for e in ents:
        m = RX.match(e.name)
        if not m or not m['stem']:
            continue
        fam.setdefault((norm(par), m['stem'], m['tail']), []).append((int(m['num']), m['let'], e.name, norm(e.path)))
fam = {k: sorted(v) for k, v in fam.items() if len(v) > 1 and (not A.family or A.family in k[1] or A.family in k[0])}
names = {x[2] for v in fam.values() for x in v}
refs = references(names)
tot = n_del = 0
for k in sorted(fam):
    v = fam[k]
    cur = v[-1]
    print('\n[%s] %s*%s  current=%s' % (k[0].replace(PRIV, ''), k[1], k[2], cur[2]))
    for rev in v[:-1]:
        r = refs.get(rev[2], [])
        size = rm_tree(rev[3], False, log) if A.sizes else 0
        prunable = not r
        print('  %-28s %s%s refs=%d %s' % (rev[2], 'PRUNABLE' if prunable else 'kept    ',
              (' %.1fGB' % (size / 2**30)) if A.sizes else '', len(r), ','.join(sorted(set(r))[:3])))
        if prunable and A.execute:
            b = rm_tree(rev[3], True, log)
            tot += b
            n_del += 1
            log('DELETED ' + rev[3] + ' %.2f GB' % (b / 2**30))
log('%s: %d families, %d deleted, %.1f GB' % ('EXECUTED' if A.execute else 'LIST ONLY', len(fam), n_del, tot / 2**30))
