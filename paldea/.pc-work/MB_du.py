"""MB_du: physical-size folder report (hardlinks counted once, links/junctions not followed).
Usage: python -B MB_du.py [root=D:/Games/Paldea] [--depth N=4] [--top N=20] [--out file]
A hardlinked file is charged to the first folder that reaches it (walk order), so totals add up to physical bytes."""
import os, sys, stat, time
import argparse
ap = argparse.ArgumentParser(); ap.add_argument('root', nargs='?', default='D:/Games/Paldea')
ap.add_argument('--depth', type=int, default=4); ap.add_argument('--top', type=int, default=20); ap.add_argument('--out')
A = ap.parse_args()
ROOT = A.root.replace(chr(92), '/').rstrip('/'); DEPTH = A.depth; TOP = A.top; OUT = A.out
seen = set(); agg = {}; logical = {}; total = 0
def walk(p, parts):
    global total
    try: it = list(os.scandir(p))
    except OSError: return
    for e in it:
        try:
            if e.is_symlink() or e.is_junction(): continue
            if e.is_dir(follow_symlinks=False): walk(e.path, parts + [e.name]); continue
            st = os.lstat(e.path)
        except OSError: continue
        key = (st.st_dev, st.st_ino)
        first = st.st_nlink <= 1 or key not in seen
        if st.st_nlink > 1: seen.add(key)
        total += st.st_size if first else 0
        for i in range(1, min(DEPTH, len(parts)) + 1):
            k = '/'.join(parts[:i])
            logical[k] = logical.get(k, 0) + st.st_size
            if first: agg[k] = agg.get(k, 0) + st.st_size
t = time.time(); walk(ROOT, [])
lines = ['root %s physical %.1f GB (scan %ds)' % (ROOT, total / 2**30, time.time() - t)]
for d in range(1, DEPTH + 1):
    rows = sorted(((v, k) for k, v in agg.items() if k.count('/') == d - 1), reverse=True)[:TOP]
    lines.append('-- depth %d top %d (physical GB / logical GB) --' % (d, TOP))
    lines += ['%8.1f %8.1f  %s' % (v / 2**30, logical[k] / 2**30, k) for v, k in rows]
txt = '\n'.join(lines)
if OUT: open(OUT, 'w', encoding='utf-8').write(txt)
print(txt[:3000])
