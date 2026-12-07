"""XR: frame-0 local rotation of the main body chain in a .tranm (from XR_skl_dump.py JSON) vs the skeleton's
rest pose: degrees off rest per bone, and the head's world pitch (rest and frame 0). Read-only, numpy only.
Usage: XR_pose0.py skl_tag anim_tag [anim_tag ...]   (tags = files in D:/Games/Paldea/temp/XR-skl)"""
import json, math, sys
import numpy as np
sys.path.insert(0, 'C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work')
import W12_env  # noqa: E402  (stub PIL + toolkit on sys.path)
W12_env.toolkit()
from za_trinity import unpack_quats
D = 'D:/Games/Paldea/temp/XR-skl/'

def mat_e(r):
    x, y, z = r['X'], r['Y'], r['Z']
    Rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx
def mat_q(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def ang(a, b):
    c = (np.trace(a.T @ b) - 1) / 2
    return round(math.degrees(math.acos(max(-1, min(1, c)))), 1)

def first_rot(t):
    ch = t['RotationChannel']
    v = ch.get('Value') or (ch.get('Values') or [None])[0] or (ch.get('Keys') or [None])[0]
    if v is None:
        return None
    return mat_q(unpack_quats(np.array([[v['X'], v['Y'], v['Z']]], dtype=np.uint16))[0])

if __name__ == '__main__':
    skl = json.load(open(D + sys.argv[1] + '.json'))['TransformNodes']
    idx = {n['Name']: i for i, n in enumerate(skl)}
    def chain(name):
        out = []
        while name:
            out.append(name); i = skl[idx[name]].get('ParentNodeIndex', -1)
            name = skl[i]['Name'] if 0 <= i < len(skl) and skl[i]['Name'] != name else None
        return out[::-1]
    body = chain('head')
    for tag in sys.argv[2:]:
        tr = {t['BoneName']: t for t in json.load(open(D + tag + '.json'))['SkeletalAnimation_']['Tracks']}
        rest_w, pose_w, row = np.eye(3), np.eye(3), []
        for b in body:
            rest = mat_e(skl[idx[b]]['Transform_']['Rotate'])
            pose = first_rot(tr[b]) if b in tr else rest
            rest_w, pose_w = rest_w @ rest, pose_w @ pose
            row.append('%s %s' % (b, ang(rest, pose)))
        # head's forward/up change in world terms
        print(tag, '|', ', '.join(row), '| head world off rest', ang(rest_w, pose_w),
              'head X-axis rest', np.round(rest_w[:, 0], 2), 'f0', np.round(pose_w[:, 0], 2))
