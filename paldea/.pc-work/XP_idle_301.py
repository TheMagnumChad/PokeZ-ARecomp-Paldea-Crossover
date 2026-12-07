"""XP: bisect partner for vy21-tracks.  rel-03's def02_idle01.tranm is the only one of Nemona's 109 clips that is
longer (801 f, 282 KB) than its companion host .tracm/.traef (301 f); pg-02's idle (clean) is 301 f.  Its 15 FIXED
helper-joint tracks also occur in 7 other clips shared with pg-02, so they are not unique to rel-03.
  xp-idle-301 : rel-03 idle, every framed channel cut to frames 0..300 (FrameCount 301), fixed tracks untouched.
  vy21-tracks : (VY) 801 f, helper tracks framed.   Clean here + blocked there -> length; reverse -> helper encoding.
Usage: XP_idle_301.py build | --check
"""
import hashlib, json, sys
import W4_ground_blend as G
import W24_tranm as T
import VY_idle_tracks as V
from VY_nemona_proof import IDLE, PRIV, REL

N = 301


def cut(raw):
    doc = G.fb_read(raw, 'tranm')
    tracks = []
    for t in doc['SkeletalAnimation_']['Tracks']:
        ch = {}
        for key, k, rot in (('Scale', 's', False), ('Rotation', 'r', True), ('Translate', 't', False)):
            c = V._ch(t, key, rot)
            if c is not None:
                frames, vals = c
                ch[k] = (frames, vals) if frames is None else (frames[:N], vals[:N])
        tracks.append((t['BoneName'], ch))
    T.pack_quat = V._pack_exact                 # shortcut: same exact-bytes patch VY_idle_tracks uses
    out = T.write_tranm(N, doc['Info']['FrameRate'], doc['Info']['PlayType_'] != 'Once', tracks)
    back = G.fb_read(out, 'tranm')
    assert back['Info'] == {**doc['Info'], 'FrameCount': N}
    for a, b in zip(doc['SkeletalAnimation_']['Tracks'], back['SkeletalAnimation_']['Tracks']):
        for key in ('Scale', 'Rotation', 'Translate'):
            ca, cb = a.get(key + 'Channel'), b.get(key + 'Channel')
            assert a.get(key + 'Channel_type') == b.get(key + 'Channel_type'), (a['BoneName'], key)
            if ca and 'Values' in ca:
                ca = {'Values': ca['Values'][:N]}
            assert ca == cb, (a['BoneName'], key)
    return out


if __name__ == '__main__':
    out = cut((REL / IDLE).read_bytes())
    if sys.argv[1:] != ['build']:
        print('XP idle-301 self-check passed', len(out)); sys.exit()
    root = PRIV / 'xp-idle-301'; assert not root.exists(), root
    p = root / 'romfs' / IDLE; p.parent.mkdir(parents=True); p.write_bytes(out)
    (root / 'xp-idle-301.json').write_text(json.dumps({'source': str(REL / IDLE), 'files': {IDLE: {
        'bytes': len(out), 'sha256': hashlib.sha256(out).hexdigest()}}}, indent=1))
    print(root / 'xp-idle-301.json')
