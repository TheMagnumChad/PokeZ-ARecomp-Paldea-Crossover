"""XN: face bake + eye glint + hair cut-out in one compatible set. xn-bake-03 ships its own LOD0/LOD1 vertex buffers
(rz skin edits) and xn-glint-01 ships rel-03's with the eyelight indices restored, so they cannot both mount. This
copies xn-bake-03, restores SV's eyelight indices in the BAKE's buffers (XN_cutout.restore_eyelight), and takes the
material files from xn-hairglint-01 (face-04 + hairup cut-out + eye glint; one trmtr, so no last-wins clash).
    XN_bake_glint.py build <xn-bake-03 dir> <xn-hairglint-01 dir> <new name>"""
import hashlib, json, shutil, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XN_cutout as C  # noqa: E402

if __name__ == '__main__':
    assert sys.argv[1:2] == ['build'] and len(sys.argv) == 5, __doc__
    bake, mats, name = Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
    root = C.PRIV / name
    assert not root.exists(), root
    doc = json.loads(next(bake.glob('*.json')).read_text(encoding='utf-8'))
    for m in doc['files']:
        dst = root / 'romfs' / m
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(bake / 'romfs' / m, dst)
    with tempfile.TemporaryDirectory() as td:
        C.restore_eyelight(bake / 'romfs' / C.MDIR, Path(td))      # LOD0/LOD1 trmbf with eyelight indices
        for p in (Path(td) / 'romfs').rglob('*.trmbf'):
            shutil.copyfile(p, root / 'romfs' / p.relative_to(Path(td) / 'romfs'))
    for p in (mats / 'romfs').rglob('*.trmtr'):
        shutil.copyfile(p, root / 'romfs' / p.relative_to(mats / 'romfs'))
    rows = {}
    for p in sorted((root / 'romfs').rglob('*')):
        if p.is_file():
            b = p.read_bytes()
            rows[p.relative_to(root / 'romfs').as_posix()] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    (root / f'{name}.json').write_text(json.dumps({'source': doc['source'], 'files': rows, 'masks': doc.get('masks'),
                                                   'from': [str(bake), str(mats)]}, indent=1), encoding='utf-8')
    print(root / f'{name}.json', len(rows))
