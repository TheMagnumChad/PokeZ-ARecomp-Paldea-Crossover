"""XP: rel-03 vs pg-02 idle (def02_idle01.tranm) track audit vs skeleton (read-only).
Per channel: type, value count vs FrameCount (framed), key frames in range/monotonic/count==values (keyed),
decoded scale ~0, |translation| huge, non-finite. Usage: XP_idle_diff.py [tranm ...]  (default: rel-03, pg-02)"""
import sys, collections, math
import W4_ground_blend as G, W24_tranm as T
from VY_nemona_proof import IDLE, PG, REL

def audit(raw, names):
    d = G.fb_read(raw, 'tranm'); n = d['Info']['FrameCount']; tr = d['SkeletalAnimation_']['Tracks']
    types, bad = collections.Counter(), []
    for t in tr:
        b = t['BoneName']
        if b not in names: bad.append((b, 'not in skeleton'))
        for ch in ('Scale', 'Rotation', 'Translate'):
            ty = t.get(ch + 'Channel_type'); c = t.get(ch + 'Channel') or {}
            types[ch[0] + ':' + str(ty)] += 1
            if ty is None: continue
            vals = c.get('Values') or ([c['Value']] if 'Value' in c else [])
            if ty.startswith('Framed') and len(vals) != n: bad.append((b, ch, ty, 'values', len(vals), 'frames', n))
            if ty.startswith('Keyed'):
                k = c.get('Keys') or []
                if len(k) != len(vals) or not k or k[0] != 0 or k[-1] != n - 1 or any(x >= y for x, y in zip(k, k[1:])):
                    bad.append((b, ch, ty, 'keys', len(k), k[:2], k[-2:], 'vals', len(vals)))
            for v in vals:
                if ch == 'Rotation':
                    q = T.unpack_quat(v['X'], v['Y'], v['Z']); nq = math.sqrt(sum(x * x for x in q))
                    if not 0.98 < nq < 1.02: bad.append((b, 'quat norm', round(nq, 3))); break
                else:
                    x = [v['X'], v['Y'], v['Z']]
                    if not all(map(math.isfinite, x)): bad.append((b, ch, 'nonfinite')); break
                    if ch == 'Scale' and min(abs(a) for a in x) < 1e-3: bad.append((b, 'zero scale', x)); break
                    if ch == 'Translate' and max(abs(a) for a in x) > 50: bad.append((b, 'big translate', x)); break
    return d, n, types, bad

if __name__ == '__main__':
    skel = G.fb_read((REL / 'ik_chara/model_uq/tr4003_00_friendxx/tr4003_00.trskl').read_bytes(), 'trskl')
    names = {x['Name'] for x in skel['TransformNodes']}
    files = sys.argv[1:] or [REL / IDLE, PG / IDLE]
    docs = []
    for f in files:
        d, n, ty, bad = audit(open(f, 'rb').read(), names); docs.append(d)
        print(str(f)[-60:], 'frames', n, 'tracks', len(d['SkeletalAnimation_']['Tracks']), dict(ty))
        print('  problems', len(bad), bad[:6])
    if len(docs) == 2:
        a, b = ({t['BoneName']: t for t in x['SkeletalAnimation_']['Tracks']} for x in docs)
        print('only first', sorted(set(a) - set(b))[:8], 'only second', sorted(set(b) - set(a))[:8])
        diff = [(k, ch, a[k].get(ch + 'Channel_type'), b[k].get(ch + 'Channel_type')) for k in a if k in b
                for ch in ('Scale', 'Rotation', 'Translate') if a[k].get(ch + 'Channel_type') != b[k].get(ch + 'Channel_type')]
        print('type diffs', len(diff), diff[:20])
