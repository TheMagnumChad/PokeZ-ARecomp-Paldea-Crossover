"""VY: <layer>-03 from a material layer (default vy58-mat-compose-02) for ONE spec's stack:
 - every file the accepted cliff layer (vy17-opaque) holds is left out (cliffs stay exactly as mounted in 85c2a);
 - every .trmtr texture binding whose target nothing mounted holds (the layer itself excluded from 'mounted' only for
   its own cgroup-borrowed names: the check is the spec's other layers + shared mods + VH overlay + the layer's own
   non-trmtr files) is put back to the binding of the same material/slot in the file below; if that also fails,
   the whole .trmtr is left out (the file below wins).
vy58-02 was fixed against 85c2's stack, which held files 85c2f does not (cliff14_01_01_ao.bntx: cgroup + vy42 only):
the refgate found 712 such names in 85c2f.
Usage: VY_mat_fix3.py SPEC LAYER_DIR OUT_DIR [KEEP_OUT_LAYER=vy17-opaque]
"""
import hashlib, json, os, posixpath, sys
from pathlib import Path

import W4_ground_blend as G
from VY_refcheck_stack import roots

PR = Path('D:/Games/Paldea/pc-agent-20261114/private')


def main(spec, layer, out, keep_out='vy17-opaque'):
    layer, out = Path(layer), Path(out); assert not out.exists(), out
    s = json.load(open(spec)); rs = [r.replace(os.sep, '/') for r in roots(spec)]
    n = len(s['env']['VH_EXTRA'].split(';'))
    if s['env'].get('VH_OVERLAY'):
        rs.append(f'{PR}/vp-overlays/{s["env"]["VH_OVERLAY"]}/romfs'.replace(os.sep, '/'))
    me = [i for i, r in enumerate(rs[:n]) if f'/{layer.name}/' in r + '/']
    pos = me[0] if me else n
    others = [r for i, r in enumerate(rs) if i not in me]
    below = rs[:pos][::-1] + rs[n:]                        # nearest layer below first, then shared mods / overlay
    src = layer / 'romfs'; skip = {p.relative_to(PR / keep_out / 'romfs').as_posix() for p in (PR / keep_out / 'romfs').rglob('*') if p.is_file()}
    own = {p.relative_to(src).as_posix() for p in src.rglob('*') if p.is_file() and p.suffix != '.trmtr'}
    have = lambda t: t in own or any(os.path.exists(os.path.join(r, t)) for r in others)
    st = dict(cliff_files_left_out=0, restored=0, files_dropped=0, files_rewritten=0); rows = {}
    for f in sorted(src.rglob('*')):
        if not f.is_file():
            continue
        rel = f.relative_to(src).as_posix()
        if rel in skip:
            st['cliff_files_left_out'] += 1; continue
        d = out / 'romfs' / rel
        if not rel.endswith('.trmtr'):
            d.parent.mkdir(parents=True, exist_ok=True); os.link(f, d); continue
        m = G.fb_read(f.read_bytes(), 'trmtr'); tgt = lambda x: posixpath.normpath(posixpath.join(posixpath.dirname(rel), x))
        bad = [(mi, ti) for mi, mat in enumerate(m['Materials']) for ti, tx in enumerate(mat['Textures']) if not have(tgt(tx['File']))]
        if not bad:
            d.parent.mkdir(parents=True, exist_ok=True); os.link(f, d); continue
        op = next((Path(r) / rel for r in below if (Path(r) / rel).exists()), None)
        orig = G.fb_read(op.read_bytes(), 'trmtr') if op else {}
        ok = True
        for mi, ti in bad:
            mat = m['Materials'][mi]; name = mat['Textures'][ti]['Name']
            om = next((x for x in orig.get('Materials', []) if x['Name'] == mat['Name']), None)
            ot = next((x for x in (om or {}).get('Textures', []) if x['Name'] == name), None)
            if ot and have(tgt(ot['File'])):
                mat['Textures'][ti]['File'] = ot['File']; st['restored'] += 1
            else:
                ok = False
        if not ok:
            st['files_dropped'] += 1; continue
        d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(G.fb_write(m, 'trmtr')); st['files_rewritten'] += 1
    for p in sorted((out / 'romfs').rglob('*')):
        if p.is_file():
            bb = p.read_bytes(); rows[p.relative_to(out / 'romfs').as_posix()] = {'sha256': hashlib.sha256(bb).hexdigest(), 'bytes': len(bb)}
    rep = dict(spec=spec, base_layer=layer.name, **st)
    (out / f'{out.name}.json').write_text(json.dumps({'src': f'VY_mat_fix3.py ({layer.name}, missing bindings restored, {keep_out} files left out)',
                                                      'report': rep, 'files': rows}, indent=1))
    print(rep)


if __name__ == '__main__':
    main(*sys.argv[1:5])
