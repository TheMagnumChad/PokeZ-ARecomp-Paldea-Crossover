"""VY: new revision of a layer with every referenced file that is ABSENT from the VH-mounted tree but present in SV
(model-local *_col.trcol colliders, models) copied raw from the SV image (W4 copies these raw too: vy67's
ground_un_area01_cave01_col.trcol is byte-equal to SV's). Everything else hard-linked. Uses VY_refcheck_stack's view of
the mounted tree (spec VH_EXTRA + shared-build/current.json mods + stock Z-A).
Usage: VY_ref_complete.py SPEC LAYER_DIR OUT_DIR
"""
import hashlib, json, os, subprocess, sys
from pathlib import Path

PY = sys.executable


def main(spec, layer, out):
    layer, out = Path(layer), Path(out); assert not out.exists(), out
    subprocess.run([PY, '-B', str(Path(__file__).with_name('VY_refcheck_stack.py')), spec, str(layer)], check=True,
                   capture_output=True, cwd=Path(__file__).parent)
    import csv
    miss = [r[0] for r in csv.reader(open(f'D:/Games/Paldea/temp/vy/refmiss-{layer.name}.tsv', encoding='utf-8'), delimiter='\t')][1:]
    from W4_streaming_tree import resolve, donor_image
    from probe_world_resources import _Budget
    sv = resolve(donor_image(), miss, _Budget(), limit=512 << 20) if miss else {}
    add = {p: bytes(b) for p, b in sv.items() if b is not None}
    rows = {}
    for f in sorted((layer / 'romfs').rglob('*')):
        if f.is_file():
            rel = f.relative_to(layer / 'romfs').as_posix(); d = out / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); os.link(f, d)
    for rel, b in add.items():
        d = out / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(b)
    for p in sorted((out / 'romfs').rglob('*')):
        if p.is_file():
            bb = p.read_bytes(); rows[p.relative_to(out / 'romfs').as_posix()] = {'sha256': hashlib.sha256(bb).hexdigest(), 'bytes': len(bb)}
    rep = {'base_layer': layer.name, 'missing': len(miss), 'added_from_sv': len(add), 'still_missing': sorted(set(miss) - set(add))}
    (out / f'{out.name}.json').write_text(json.dumps({'src': f'VY_ref_complete.py ({layer.name} + SV refs)', 'report': rep, 'files': rows}, indent=1))
    print({k: (v if k != 'still_missing' else v[:4]) for k, v in rep.items()})


if __name__ == '__main__':
    main(*sys.argv[1:4])
