"""VY round 59: next single-change overlays for Nemona's exploding mesh (planes/shards).
  idle     : ONLY chars3g-pg-02's idle01 .tranm (rel-03 look-at kept). rel-03's RZ-baked idle (801 f) is valid data
             (no bad quats/scales, every track on her skeleton) but holds the 14 arm/leg roll/sub twist helpers and
             back_hair_01 fixed, which pg-02's 301-frame idle animates.
  nospring : the v2 host tr4003_00_base.trssp (teaser hair, mounted in ALL runs) with its 5 chains and 5 colliders
             removed. It names 18 joints her SV skeleton lacks (host left/right/front/center_hair_*, spine2, spine3):
             a spring writing to unresolved joints is the shared suspect for the shards that remain with pg-02.
Writes private/vy19-<name>/romfs + vy19-<name>.json.   Usage: VY_nemona_proof2.py build | --check
"""
import hashlib, json, sys
from pathlib import Path

import W24_secondary as S
from VY_nemona_proof import DIR, IDLE, PG, PRIV

SSP = DIR + 'tr4003_00_base.trssp'
V2 = PRIV / 'vq-keep/w24-chars2-tr0040/romfs' / SSP


def nospring():
    raw = V2.read_bytes()
    assert hashlib.sha256(raw).hexdigest().startswith('30fb0278b139'), 'not the v2 teaser trssp'
    d = S.decode(raw, 'ssp_root')
    assert len(d[7]) == 5 and len(d[8]) == 5
    d[7], d[8] = [], []
    out = S.encode(d, 'ssp_root')
    back = S.decode(out, 'ssp_root')
    assert back[7] == [] and back[8] == [] and [back[k] for k in (1, 2, 3, 4, 5)] == [d[k] for k in (1, 2, 3, 4, 5)]
    return out


def variants():
    return {'idle': {IDLE: (PG / IDLE).read_bytes()}, 'nospring': {SSP: nospring()}}


if __name__ == '__main__':
    v = variants()
    if sys.argv[1:] != ['build']:
        print('VY19 self-check passed:', {k: list(f) for k, f in v.items()}); sys.exit()
    for name, files in v.items():
        root = PRIV / f'vy19-{name}'
        assert not root.exists(), root
        rows = {}
        for rel, body in files.items():
            p = root / 'romfs' / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(body)
            rows[rel] = {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
        (root / f'vy19-{name}.json').write_text(json.dumps({'files': rows}, indent=1), encoding='utf-8')
        print(root / f'vy19-{name}.json')
