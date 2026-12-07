"""VY: <layer>-NN = layer (hard links) + exactly the names the refgate flags for it in SPEC (accepted names excluded),
copied raw from the SV image. Names SV lacks are listed as still_missing (then the gate still fails).
Usage: VY_ref_add.py SPEC LAYER_DIR OUT_DIR
"""
import hashlib, json, os, sys
from pathlib import Path

import VY_refgate as R


def main(spec, layer, out):
    layer, out = Path(layer), Path(out); assert not out.exists(), out
    acc = set().union(*R.accepted().values())          # names proven harmless in runs that arrived (any layer)
    miss = sorted(set(R.gate(spec).get(layer.name, [])) - acc)
    from W4_streaming_tree import resolve, donor_image
    from probe_world_resources import _Budget
    sv = resolve(donor_image(), miss, _Budget(), limit=512 << 20) if miss else {}
    add = {p: bytes(b) for p, b in sv.items() if b is not None}
    for f in sorted((layer / 'romfs').rglob('*')):
        if f.is_file():
            d = out / 'romfs' / f.relative_to(layer / 'romfs'); d.parent.mkdir(parents=True, exist_ok=True); os.link(f, d)
    for rel, b in add.items():
        d = out / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(b)
    rows = {}
    for p in sorted((out / 'romfs').rglob('*')):
        if p.is_file():
            bb = p.read_bytes(); rows[p.relative_to(out / 'romfs').as_posix()] = {'sha256': hashlib.sha256(bb).hexdigest(), 'bytes': len(bb)}
    rep = {'spec': spec, 'base_layer': layer.name, 'flagged': len(miss), 'added_from_sv': len(add), 'still_missing': sorted(set(miss) - set(add))}
    (out / f'{out.name}.json').write_text(json.dumps({'src': f'VY_ref_add.py ({layer.name} + refgate-flagged SV files)', 'report': rep, 'files': rows}, indent=1))
    print({k: (v if k != 'still_missing' else v[:3]) for k, v in rep.items()})


if __name__ == '__main__':
    main(*sys.argv[1:4])
