"""XN round 36: xn-haircard-a2 / -b2 = xn-haircard-a / -b with no dangling texture name (VY_refgate stall fix). Static.

The stock tr0005 hairstyle template (XN_haircard.rebuild) left RimLightMaskMap = 'tr0005_00_hairstyle_00_ao.bntx', a
file of tr0005's own folder that nothing mounted holds under tr4003_00_friendxx/ (loader stall, runs 88hc1/88hc2
parked). Every template-owned name (tr0005_*) left in the rebuilt hairup material is re-pointed to Nemona's own
OcclusionMap file (the shared ../../share/common/sh_white_msk/sh_white_msk.bntx: she has no AO map), i.e. no rim-light
masking, as her converted material has. Mask .bntx and every other byte are copied from -a / -b unchanged.
    XN_haircard2.py build a|b     -> private/xn-haircard-<kind>2 (+ json, VH form); refuses an existing stage
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_convert as V  # noqa: E402
import XN_haircard as H  # noqa: E402


def own_occlusion(pm, f):
    doc = V.fb_json(H.BASE / H.MDIR / f, pm.TRMTR)
    m = next(m for m in doc['Materials'] if m['Name'] == 'hairup')
    return next(t['File'] for t in m['Textures'] if t['Name'] == 'OcclusionMap')


def build(kind):
    src, root = H.PRIV / f'xn-haircard-{kind}', H.PRIV / f'xn-haircard-{kind}2'
    if root.exists():
        raise SystemExit(f'{root} exists')
    _, pm = V.toolkit()
    out, fixed = {}, []
    for p in sorted((src / 'romfs').rglob('*')):
        if not p.is_file():
            continue
        rel = p.relative_to(src / 'romfs').as_posix()
        raw = p.read_bytes()
        if rel.endswith('.trmtr'):
            doc = V.fb_json(p, pm.TRMTR)
            occ = own_occlusion(pm, p.name)
            for m in doc['Materials']:
                if m['Name'] != 'hairup':
                    continue
                for t in m['Textures']:
                    if t['File'].startswith('tr0005_'):
                        fixed.append((p.name, t['Name'], t['File'], occ))
                        t['File'] = occ
            raw = V.fb_bytes(doc, pm.TRMTR, p.name)
            back = V.fb_json_bytes(raw, pm.TRMTR) if hasattr(V, 'fb_json_bytes') else None
            if back is not None and back != doc:
                raise SystemExit(f'{rel}: readback differs')
        out[rel] = raw
    if not fixed:
        raise SystemExit('nothing to re-point')
    for rel, raw in out.items():
        t = root / 'romfs' / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        with open(t, 'xb') as f:
            f.write(raw)
    old = json.loads((src / f'xn-haircard-{kind}.json').read_text(encoding='utf-8'))
    doc = dict(old, files={r: {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()} for r, b in out.items()},
               revision=f'{kind}2', repointed=[list(x) for x in fixed])
    (root / f'xn-haircard-{kind}2.json').write_text(json.dumps(doc, indent=1), encoding='utf-8')
    return root, fixed


if __name__ == '__main__':
    if sys.argv[1:2] != ['build'] or sys.argv[2:] not in (['a'], ['b']):
        raise SystemExit(__doc__)
    r, fx = build(sys.argv[2])
    print(r, fx)
