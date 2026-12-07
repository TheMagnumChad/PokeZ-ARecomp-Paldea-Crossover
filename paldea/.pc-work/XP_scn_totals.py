"""XP: instance totals of the trins a run actually read (romfs-reads.log), per scene dir; NaN/zero/huge scale check.
Usage: XP_scn_totals.py <run dir> [romfs root]   (read-only)"""
import sys, re, collections
from pathlib import Path
import numpy as np
import W4V_grass as W
run = Path(sys.argv[1]); root = Path(sys.argv[2] if len(sys.argv) > 2 else
     'D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')
reads = [l.split()[0] for l in (run / 'romfs-reads.log').read_text(errors='replace').splitlines() if l.strip().endswith('') and '.trins' in l]
per = collections.Counter(); files = collections.Counter(); worst = []; bad = []
for p in dict.fromkeys(reads):
    f = root / p
    if not f.exists(): per['(not in store) ' + p.rsplit('/', 2)[0]] += 0; files['(not in store) ' + p.rsplit('/', 2)[0]] += 1; continue
    cnt, m = W.read_trins(f.read_bytes()); m = m.astype(float); assert cnt == len(m), (p, cnt, len(m))
    d = p.rsplit('/', 1)[0]; per[d] += len(m); files[d] += 1; worst.append((len(m), p.rsplit('/', 1)[1]))
    sc = np.linalg.norm(m[:, :3, :3], axis=2)
    if not np.isfinite(m).all() or (sc < 1e-3).any() or (sc > 100).any() or (np.abs(m[:, 3, :3]) > 1e5).any():
        bad.append(p)
for d in per: print(f'{files[d]:4d} files {per[d]:7d} inst  {d[-60:]}')
print('total instances', sum(per.values()), 'largest sets', sorted(worst)[-3:], 'bad transforms', len(bad), bad[:3])
