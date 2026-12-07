"""VY: vy20-hair. The ask was "v2 rigid file with names fixed to chars3"; that file already exists as rel-03's v3
trssp (same globals and per-joint params as v2, chains on her real back_hair_01-03 / front_hair_a_01-02 / b_01 / c_01,
colliders on real bones; W24_springcheck passes) and it was dropped for the same blow-up ("dark mass above her head").
So vy20 = v3 chains with the 5 body colliders (head/spine_03/spine_02/shoulders) removed: her hair roots sit 0.23-0.34 m
from the head joint at the head sphere's edge, and a chain constrained from inside a collider is the usual spring
blow-up. Hair still swings (gravity/inertia), it just can no longer collide with head/shoulders (may clip in fast turns).
Usage: VY_hair_v20.py build | --check
"""
import hashlib, json, sys

import W24_secondary as S
import W24_springcheck as C
from VY_nemona_proof import DIR, PRIV, REL

SSP = DIR + 'tr4003_00_base.trssp'
SKL = 'ik_chara/model_uq/tr4003_00_friendxx/tr4003_00.trskl'


def hair():
    raw = (REL / SSP).read_bytes()
    assert hashlib.sha256(raw).hexdigest().startswith('25f38e57fc04'), 'not the v3 trssp'
    d = S.decode(raw, 'ssp_root')
    assert len(d[7]) == 4 and len(d[8]) == 5
    d[8] = []
    for c in d[7]:
        c.pop(10, None)                    # per-chain collider index lists point at the removed colliders
    out = S.encode(d, 'ssp_root')
    rig = S.rig_of((REL / SKL).read_bytes())
    assert C.check(out, rig) == [], C.check(out, rig)
    back = S.decode(out, 'ssp_root')
    assert back[8] == [] and [[j[0] for j in c[1]] for c in back[7]] == [[j[0] for j in c[1]] for c in d[7]]
    return out


if __name__ == '__main__':
    body = hair()
    if sys.argv[1:] != ['build']:
        print('VY20 self-check passed: v3 chains kept, colliders removed, springcheck ok'); sys.exit()
    root = PRIV / 'vy20-hair'; assert not root.exists()
    p = root / 'romfs' / SSP; p.parent.mkdir(parents=True); p.write_bytes(body)
    (root / 'vy20-hair.json').write_text(json.dumps({'files': {SSP: {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}}}, indent=1))
    print(root / 'vy20-hair.json')
