"""XP: merge surviving QA runs' cache/shader_seen.txt (variants each run built that the shipped Z-A list lacks) into one
deduplicated list in the shipped list's format, plus an area table (which areas each variant was met in; area from
VQ's perf census, else '?'). Read-only on the runs.
  out: D:/Games/Paldea/temp/xp-shader-seed/paldea_variants.txt   (LARECOMP_SHADER_LIST-ready: G/C lines only)
       D:/Games/Paldea/temp/xp-shader-seed/paldea_variants_areas.tsv
Usage: XP_seen_merge.py"""
import collections, csv, glob, os, re

Q = 'D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/'
OUT = 'D:/Games/Paldea/temp/xp-shader-seed/'
SHIPPED = 'D:/Games/Paldea/PokeZ-ARecomp-Paldea-Crossover/runtime/nvn/shader_variants_za.txt'


def key(line):  # a record without volatile fields: the line itself (records are canonical text, shader_rec_format)
    return line.strip()


area = {}
try:
    for r in csv.DictReader(open('D:/Games/Paldea/temp/vq/perf-census.tsv', encoding='utf-8'), delimiter='\t'):
        area[r['run']] = r['area']
except OSError:
    pass
shipped = {key(l) for l in open(SHIPPED, encoding='utf-8', errors='replace') if l[:1] in 'GC'}
recs, runs_of, games = {}, collections.defaultdict(set), collections.Counter()
files = sorted(glob.glob(Q + '*/data/cache/shader_seen.txt'))
for f in files:
    run = f[len(Q):].split('/')[0].split('\\')[0]
    for l in open(f, encoding='utf-8', errors='replace'):
        if l.startswith('# shader_seen game'):
            games[l.split()[-1]] += 1
        elif l[:1] in 'GC':
            k = key(l)
            recs.setdefault(k, l.rstrip('\n'))
            runs_of[k].add(area.get(run, '?') + ':' + run)
new = [k for k in recs if k not in shipped]
os.makedirs(OUT, exist_ok=True)
with open(OUT + 'paldea_variants.txt', 'w', encoding='utf-8', newline='\n') as o:
    for k in sorted(new):
        o.write(recs[k] + '\n')
by_area = collections.Counter()
with open(OUT + 'paldea_variants_areas.tsv', 'w', encoding='utf-8', newline='\n') as o:
    o.write('record_sha\tkind\tareas\truns\n')
    for k in sorted(new):
        areas = sorted({a.split(':')[0] for a in runs_of[k]})
        for a in areas: by_area[a] += 1
        import hashlib
        o.write(f"{hashlib.sha1(k.encode()).hexdigest()[:12]}\t{k[0]}\t{','.join(areas)}\t{len(runs_of[k])}\n")
print(f'files {len(files)} (game ids {dict(games)}), records {len(recs)}, not in shipped {len(new)} '
      f'(G {sum(k[0] == "G" for k in new)}, C {sum(k[0] == "C" for k in new)}), shipped list {len(shipped)}')
print('variants met per area (top):', by_area.most_common(12))
