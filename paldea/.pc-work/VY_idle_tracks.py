"""VY round 59i: Nemona's rel-03 idle (def02_idle01.tranm, 801 f) holds back_hair_01 + 14 TwistBend helper joints
(*_roll / *_sub) as FIXED tracks (one constant, ~rest). pg-02's idle (clean, 59h) and stock Z-A idles (Lida tr0007:
helpers Keyed/Framed, 301 f) never use a fixed track on those joints. vy21 = rel-03's idle with ONLY those 15 joints'
rotation re-encoded as per-frame tracks of the same value (801 identical frames); every other channel is checked
byte-identical after the round trip. Clean -> the fixed-track encoding on helper joints is the cause (converter rule:
emit framed/keyed tracks for every HelperBones output and spring joint). Blocked -> the 801-frame length / values.
validate(tranm, skel) is the rule as a check.   Usage: VY_idle_tracks.py build | --check
"""
import hashlib, json, sys

import W4_ground_blend as G
import W24_tranm as T
from VY_nemona_proof import DIR, IDLE, PG, PRIV, REL

JOINTS_EXTRA = ('back_hair_01',)


def helpers(skel):
    return {h['Output'] for h in skel.get('HelperBones', [])}


def validate(tranm_doc, skel):
    """Joints that are HelperBones outputs (or back_hair_01) but carry a FIXED rotation track."""
    want = helpers(skel) | set(JOINTS_EXTRA)
    return sorted(t['BoneName'] for t in tranm_doc['SkeletalAnimation_']['Tracks']
                  if t['BoneName'] in want and t.get('RotationChannel_type') == 'FixedRotationTrack')


ORIG = {}                                    # unpacked quat -> its original packed u16 triple (keeps bytes exact)


def _pack_exact(q, _orig=T.pack_quat):
    return ORIG.get(tuple(float(x) for x in q)) or _orig(q)


def _ch(t, key, rot):
    ty, c = t.get(key + 'Channel_type'), t.get(key + 'Channel') or {}
    if ty is None:
        return None
    if ty.startswith('Fixed'):
        v = [c['Value']]
        frames = None
    else:
        v = c['Values']; frames = list(range(len(v)))
    if not rot:
        return frames, [(x['X'], x['Y'], x['Z']) for x in v]
    vals = []
    for x in v:
        q = tuple(float(c) for c in T.unpack_quat(x['X'], x['Y'], x['Z']))
        ORIG.setdefault(q, (x['X'], x['Y'], x['Z']))
        vals.append(q)
    return frames, vals


def rebuild(raw, skel, joints):
    doc = G.fb_read(raw, 'tranm')
    n = doc['Info']['FrameCount']
    tracks = []
    for t in doc['SkeletalAnimation_']['Tracks']:
        ch = {}
        for key, k, rot in (('Scale', 's', False), ('Rotation', 'r', True), ('Translate', 't', False)):
            c = _ch(t, key, rot)
            if c is not None:
                ch[k] = c
        if t['BoneName'] in joints:
            frames, vals = ch['r']; assert frames is None
            ch['r'] = (list(range(n)), [vals[0]] * n)
        tracks.append((t['BoneName'], ch))
    T.pack_quat = _pack_exact                 # shortcut: module-level patch, only this script uses it
    out = T.write_tranm(n, doc['Info']['FrameRate'], doc['Info']['PlayType_'] != 'Once', tracks)
    back = G.fb_read(out, 'tranm')
    assert back['Info'] == doc['Info']
    for a, b in zip(doc['SkeletalAnimation_']['Tracks'], back['SkeletalAnimation_']['Tracks']):
        assert a['BoneName'] == b['BoneName']
        if a['BoneName'] in joints:
            assert b['RotationChannel_type'] == 'FramedRotationTrack' and len(b['RotationChannel']['Values']) == n
            assert all(v == a['RotationChannel']['Value'] for v in b['RotationChannel']['Values'])
            a = {k: v for k, v in a.items() if not k.startswith('Rotation')}; b = {k: v for k, v in b.items() if not k.startswith('Rotation')}
        assert a == b, a['BoneName']
    return out


def files():
    skel = G.fb_read((REL / 'ik_chara/model_uq/tr4003_00_friendxx/tr4003_00.trskl').read_bytes(), 'trskl')
    raw = (REL / IDLE).read_bytes()
    bad = validate(G.fb_read(raw, 'tranm'), skel)
    assert len(bad) == 11, bad                 # 10 HelperBones outputs held + back_hair_01
    pg = G.fb_read((PG / IDLE).read_bytes(), 'tranm')['SkeletalAnimation_']['Tracks']
    rel = G.fb_read(raw, 'tranm')['SkeletalAnimation_']['Tracks']
    framed = lambda ts: {x['BoneName'] for x in ts if x.get('RotationChannel_type') == 'FramedRotationTrack'}
    joints = framed(pg) - framed(rel)          # the 15 joints pg-02 animates and rel-03 holds
    assert len(joints) == 15 and set(bad) <= joints, (joints, bad)
    out = rebuild(raw, skel, joints)
    assert validate(G.fb_read(out, 'tranm'), skel) == []
    return {IDLE: out}, bad


if __name__ == '__main__':
    f, bad = files()
    if sys.argv[1:] != ['build']:
        print('VY21 self-check passed; fixed helper tracks in rel-03 idle:', bad); sys.exit()
    root = PRIV / 'vy21-tracks'; assert not root.exists(); rows = {}
    for rel, body in f.items():
        p = root / 'romfs' / rel; p.parent.mkdir(parents=True); p.write_bytes(body)
        rows[rel] = {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
    (root / 'vy21-tracks.json').write_text(json.dumps({'files': rows}, indent=1)); print(root / 'vy21-tracks.json')
