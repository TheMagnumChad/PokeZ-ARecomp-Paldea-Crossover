"""XP: [vtxstate] blocks of VH runs (read-only). Frame = last 'frame N' seen in game.log before the block (host present
count, the frame_NNNNN numbering). Per block: frame, vs, attribs read / bound mask, a0, stride0, vb0 size, last attrib
words, list depths. Key for cross-run comparison = (vs, read mask, nattrib, stride0, vb0 size).
Usage: XP_vtxstate.py [--after N] run [run ...]   (run = vhn-75a2 etc.)"""
import re, sys, collections
Q = 'D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/'
HDR = re.compile(r'\[vtxstate\] vs (\w+) reads attribs (0x\w+|0), bound (\d+) attribs \((0x\w+|0)\) a0 (0x\w+|0) stream0 stride (\d+), vb0 (\w+)\+(\d+)')
SUB = re.compile(r'\[vtxstate\]\s+(\w+)\s+n (\d+) (\w+) (\w+) \| (\w+) (\w+) (\w+) (\w+) \(list depth (\d+)\)')
FR = re.compile(r'\bframe (\d+)')

def blocks(run):
    out, frame, cur = [], 0, None
    for line in open(Q + run + '/game.log', encoding='utf-8', errors='replace'):
        m = HDR.search(line)
        if m:
            cur = {'frame': frame, 'vs': m[1], 'read': int(m[2], 16), 'n': int(m[3]), 'have': m[4], 'a0': m[5],
                   'stride': int(m[6]), 'vb': m[7], 'vbsize': int(m[8]), 'binds': []}
            out.append(cur); continue
        s = SUB.search(line)
        if s and cur is not None:
            cur['binds'].append((s[1], int(s[2]), s[3], s[4], s.group(5, 6, 7, 8), int(s[9]))); continue
        if '[vtxstate]' in line and 'skipped draw' in line:
            out.append({'frame': frame, 'skip': line.strip()[:150]}); cur = None; continue
        f = FR.search(line)
        if f and '[vtxstate]' not in line: frame = int(f[1]); cur = None
    return out

def key(b): return (b['vs'], hex(b['read']), b['n'], b['stride'], b['vbsize'])

if __name__ == '__main__':
    a = sys.argv[1:]; after = 0
    if a[:1] == ['--after']: after = int(a[1]); a = a[2:]
    keys = {}
    for run in a:
        bs = [b for b in blocks(run) if 'vs' in b]
        keys[run] = {key(b) for b in bs if b['frame'] >= after}
        print(f'== {run}: {len(bs)} blocks, {sum(b["frame"] >= after for b in bs)} at/after f{after}')
        for b in bs:
            if b['frame'] < after: continue
            at = [x for x in b['binds'] if x[0] == 'attrib']; pg = [x for x in b['binds'] if x[0] == 'prog']
            print(f"  f{b['frame']:6d} vs {b['vs']} read {b['read']:#x} bound {b['n']} a0 {b['a0']} stride {b['stride']} vb0 +{b['vbsize']} "
                  f"last attrib {at[-1][4] if at else '-'} prog {pg[-1][3] if pg else '-'} depths {sorted({x[5] for x in b['binds']})}")
    allk = set().union(*keys.values())
    for k in sorted(allk):
        print('  key', k, 'in', [r for r in a if k in keys[r]])
