"""XP: rel-03 vs pg-02 idle pose on the joints Nemona's lowerbody mesh (shorts + shoes) is skinned to (read-only).
Per joint: rest (trskl) vs rel value at frames 0/300/800 vs pg frames 0/300: rotation angle from rest (deg), translate."""
import math, numpy as np
import W4_ground_blend as G, W24_tranm as T
from VY_nemona_proof import REL, PG, IDLE
M = 'ik_chara/model_uq/tr4003_00_friendxx/tr4003_00.'
sk = G.fb_read((REL / (M + 'trskl')).read_bytes(), 'trskl'); nodes = sk['TransformNodes']
jn = {n.get('JointInfoIndex', -1): n['Name'] for n in nodes}
rest = {n['Name']: n['Transform_'] for n in nodes}
msh = G.fb_read((REL / (M + 'trmsh')).read_bytes(), 'trmsh')
low = next(m for m in msh['Meshes'] if m['Name'] == 'lowerbody_mesh_shape')
joints = [jn[w['RigIndex']] for w in low['boneWeight']]
def q_euler(r):   # trskl Rotate is XYZ euler radians
    cx, sx = math.cos(r['X'] / 2), math.sin(r['X'] / 2); cy, sy = math.cos(r['Y'] / 2), math.sin(r['Y'] / 2); cz, sz = math.cos(r['Z'] / 2), math.sin(r['Z'] / 2)
    return np.array([sx*cy*cz - cx*sy*sz, cx*sy*cz + sx*cy*sz, cx*cy*sz - sx*sy*cz, cx*cy*cz + sx*sy*sz])
def ang(a, b): return round(math.degrees(2 * math.acos(min(1, abs(float(np.dot(a, b)))))), 1)
def tracks(root): return {t['BoneName']: t for t in G.fb_read((root / IDLE).read_bytes(), 'tranm')['SkeletalAnimation_']['Tracks']}
R, P = tracks(REL), tracks(PG)
def rot(t, f):
    c = t['RotationChannel']; v = c['Value'] if 'Value' in c else c['Values'][min(f, len(c['Values']) - 1)]
    return np.array(T.unpack_quat(v['X'], v['Y'], v['Z']), float)
def tr(t, f):
    c = t['TranslateChannel']; v = c['Value'] if 'Value' in c else c['Values'][min(f, len(c['Values']) - 1)]
    return np.array([v['X'], v['Y'], v['Z']])
print('lowerbody joints', len(joints))
for j in joints:
    if j not in R: print(j, 'no track'); continue
    q0 = q_euler(rest[j]['Rotate']); r, p = R[j], P[j]
    print(f"{j:22s} rel {r['RotationChannel_type'][:5]} d_rest {[ang(rot(r, f), q0) for f in (0, 300, 800)]} "
          f"pg {p['RotationChannel_type'][:5]} d_rest {[ang(rot(p, f), q0) for f in (0, 300)]} rel-pg@0 {ang(rot(r, 0), rot(p, 0))} "
          f"dT {np.round(tr(r, 0) - tr(p, 0), 3).tolist()}")
