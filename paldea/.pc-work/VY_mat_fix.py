"""VY: <layer>-02 (VY_FIX_LAYER=vy58-mat-compose default; vy62-mat-route same defect, built on vy58) = layer with every texture binding that names a file ABSENT from the VH-mounted tree put back
to the material's original binding. vy58 (vy53 share + vy55 dedupe) chose canonical copies from 'effective bytes'
that included the VX candidate stores (cgroup@*) and vy42/vy38, which VH runs do not mount: 717 targets / 188 materials
(Mesagoza c01 model folders, route trees e.g. oak01_cv00 -> objects_un_c01bridgegate01_floor_brick_mtl.bntx) did not
exist in 85c2/85c3/85c2m, and the loader waited forever (reads stop right before oak01_cv00's LOD1, never requested).
Original binding = the same material/slot in the effective file below vy58 (stack layers before it, then the base store).
Usage: VY_mat_fix58.py SPEC OUT     (SPEC = the smallest stack it will be mounted in, e.g. vhn-85c2)
"""
import hashlib, json, os, posixpath, sys
from pathlib import Path

import W4_ground_blend as G
from VY_refcheck_stack import roots

V58 = Path('D:/Games/Paldea/pc-agent-20261114/private') / os.environ.get('VY_FIX_LAYER', 'vy58-mat-compose')


def main(spec, out):
    out = Path(out); assert not out.exists(), out
    rs = roots(spec)
    below = [r for r in rs if V58.name not in r]           # layers mounted below/alongside + base store
    have = lambda t: any(os.path.exists(os.path.join(r, t)) for r in rs)
    src = V58 / 'romfs'; fixed = unresolved = mats = 0; rows = {}
    for f in sorted(src.rglob('*')):
        if not f.is_file():
            continue
        rel = f.relative_to(src).as_posix(); d = out / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True)
        if not rel.endswith('.trmtr'):
            os.link(f, d); continue
        b = f.read_bytes(); m = G.fb_read(b, 'trmtr'); bad = []
        for mi, mat in enumerate(m['Materials']):
            for ti, tx in enumerate(mat['Textures']):
                if not have(posixpath.normpath(posixpath.join(posixpath.dirname(rel), tx['File']))):
                    bad.append((mi, ti))
        if not bad:
            os.link(f, d); continue
        orig_p = next((Path(r) / rel for r in reversed(below) if (Path(r) / rel).exists()), None)
        orig = G.fb_read(orig_p.read_bytes(), 'trmtr') if orig_p else None
        for mi, ti in bad:
            mat = m['Materials'][mi]; name = mat['Textures'][ti]['Name']
            om = next((x for x in (orig or {}).get('Materials', []) if x['Name'] == mat['Name']), None)
            ot = next((x for x in (om or {}).get('Textures', []) if x['Name'] == name), None)
            if ot and have(posixpath.normpath(posixpath.join(posixpath.dirname(rel), ot['File']))):
                mat['Textures'][ti]['File'] = ot['File']; fixed += 1
            else:
                unresolved += 1
        mats += 1
        d.write_bytes(G.fb_write(m, 'trmtr'))
    for p in sorted((out / 'romfs').rglob('*')):
        if p.is_file():
            bb = p.read_bytes(); rows[p.relative_to(out / 'romfs').as_posix()] = {'sha256': hashlib.sha256(bb).hexdigest(), 'bytes': len(bb)}
    rep = {'spec': spec, 'materials_rewritten': mats, 'bindings_restored': fixed, 'bindings_unresolved': unresolved}
    (out / f'{out.name}.json').write_text(json.dumps({'src': 'VY_mat_fix58.py (vy58 + missing bindings restored)', 'report': rep,
                                                      'files': rows}, indent=1))
    print(rep)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
