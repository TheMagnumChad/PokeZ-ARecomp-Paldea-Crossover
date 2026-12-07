"""VY: make a stalled run name its own suspects (static; reads the run's romfs-reads.log + the spec's layer stack).
  stall LABEL [N]   last N reads (default 60) before the stall, each attributed to the LAST stack layer that provides the
                    file ('base' = shared build / stock), plus the last scene (.trscn/.trsot) and .trins groups opened
                    and a per-layer count of the final 3 s of reads. A layer that provides most of the final reads, or
                    the open scene, is the first suspect.
  empties LABEL     every near-empty resource the stack mounts (.trmsh/.trmbf < 128 B, .trins < 128 B, .trmdl < 64 B)
                    with its referrers inside the stack (.trmdl next to a mesh; .trscn naming a .trins).
LABEL = vhn-<x> (spec D:/Games/Paldea/temp/vh/<LABEL>-spec.json; run D:/.../unified-za-qa/<LABEL>).
"""
import glob, json, os, sys
from collections import Counter, defaultdict

QA = 'D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa'


def stack(label):
    s = json.load(open(f'D:/Games/Paldea/temp/vh/{label}-spec.json'))
    out = []
    for e in s['env']['VH_EXTRA'].split(';'):
        p, _, v = e.partition('|'); d = os.path.dirname(p)
        out.append((os.path.basename(d) + ('|' + v if v else ''), os.path.join(d, v, 'romfs') if v else os.path.join(d, 'romfs')))
    return out


def owner(layers, rel):
    for name, r in reversed(layers):
        if os.path.exists(os.path.join(r, rel)):
            return name
    return 'base'


def stall(label, n=60):
    layers = stack(label)
    rows = [l.split() for l in open(f'{QA}/{label}/romfs-reads.log', encoding='utf-8', errors='replace')]
    rows = [(int(r[3]), r[0]) for r in rows if len(r) >= 4 and r[0] != '?' and 'Stream.pck' not in r[0]]
    end = rows[-1][0]
    print(f'{label}: last non-audio read at {end} ms')
    for t, p in rows[-n:]:
        print(f'{t - end:7d} {owner(layers, p):28.28} {p[:110]}')
    for ext in ('.trscn', '.trsot', '.trins'):
        last = [p for _, p in rows if p.endswith(ext)][-3:]
        print('last', ext, [f'{p} ({owner(layers, p)})' for p in last])
    print('final 3 s by layer:', Counter(owner(layers, p) for t, p in rows if t >= end - 3000).most_common(8))


def empties(label):
    layers = stack(label); lim = {'.trmsh': 128, '.trmbf': 128, '.trins': 128, '.trmdl': 64}
    hits = defaultdict(list)
    for name, r in layers:
        for ext, mx in lim.items():
            for f in glob.glob(r + '/**/*' + ext, recursive=True):
                if os.path.getsize(f) < mx:
                    hits[name].append(os.path.relpath(f, r).replace(os.sep, '/'))
    for name, fs in hits.items():
        by = Counter(os.path.splitext(f)[1] for f in fs)
        print(name, dict(by), fs[:2])
        refs = Counter()
        trins = {os.path.basename(f).encode() for f in fs if f.endswith('.trins')}
        if trins:
            for n2, r in layers:
                for sc in glob.glob(r + '/**/*.trscn', recursive=True):
                    b = open(sc, 'rb').read()
                    k = sum(1 for t in trins if t in b)
                    if k:
                        refs[n2] += k
            print('   .trins referrers (scene hits per layer):', dict(refs))
        msh = [f for f in fs if f.endswith('.trmsh')]
        if msh:
            print(f'   {len(msh)} meshes; referrer = the .trmdl in the same folder (folders: {len({os.path.dirname(f) for f in msh})})')


if __name__ == '__main__':
    {'stall': lambda: stall(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 60),
     'empties': lambda: empties(sys.argv[2])}[sys.argv[1]]()
