"""MB_sizes: physical size (hardlinks counted once across the whole list, links not followed) of prune candidates.
Usage: python -B MB_sizes.py <listfile> <outfile>   listfile: one folder path per line; output sorted, with total.
For runs it sizes only what MB_prune_runs would delete (data minus logs/frames, save, data-home)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from MB_common import norm
KEEP = ('data/logs', 'data/build/frames', 'data/za/build/frames', 'data/za/logs')
seen = set()
def size(p, rel, skip):
    n = 0
    try: it = list(os.scandir(p))
    except OSError: return 0
    for e in it:
        r = rel + '/' + e.name
        if skip and r in KEEP: continue
        try:
            if e.is_symlink() or e.is_junction(): continue
            if e.is_dir(follow_symlinks=False): n += size(e.path, r, skip); continue
            st = e.stat(follow_symlinks=False)
        except OSError: continue
        if st.st_nlink > 1:
            k = (st.st_dev, st.st_ino)
            if k in seen: continue
            seen.add(k)
        n += st.st_size
    return n
rows = []
for ln in open(sys.argv[1], encoding='utf-8'):
    p = norm(ln.strip())
    if not p: continue
    if p.endswith('#run'):
        p = p[:-4]; b = sum(size(p + '/' + s, s, s == 'data') for s in ('data', 'save', 'data-home') if os.path.isdir(p + '/' + s))
    else: b = size(p, '', False)
    rows.append((b, p))
rows.sort(reverse=True)
with open(sys.argv[2], 'w', encoding='utf-8') as f:
    f.write('TOTAL %.1f GB physical, %d folders\n' % (sum(b for b, _ in rows) / 2**30, len(rows)))
    for b, p in rows: f.write('%8.2f GB  %s\n' % (b / 2**30, p))
