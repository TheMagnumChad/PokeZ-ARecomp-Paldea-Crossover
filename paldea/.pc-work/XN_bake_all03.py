"""XN: the face bake (blink + mouth) composed on xn-chars-all-03, for mounting AFTER the all-03 Nemona subset.
xn-bake-04 ships its own LOD0 mesh (rz skin, VisibilityShapes still set) and material files (face-04 era), so mounted
after all-03 it would bring back the hidden brows/lashes and drop all-03's materials. This layer = xn-bake-04's files
minus the two material files (all-03's stay in effect), with VisibilityShapes stripped from the bake's LOD0 mesh
(XN_vis.strip). Buffers are bake-04's (rz skin + eyelight indices restored, as all-03's).
    XN_bake_all03.py build <new name>   -> private/<new name> (+ <new name>.json, VH form)"""
import hashlib, json, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XN_vis  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
BAKE = PRIV / 'xn-bake-04'

if __name__ == '__main__':
    assert sys.argv[1:2] == ['build'] and len(sys.argv) == 3, __doc__
    name = sys.argv[2]
    root = PRIV / name
    assert not root.exists(), root
    doc = json.loads((BAKE / 'xn-bake-04.json').read_text(encoding='utf-8'))
    rows, stripped = {}, []
    for m in doc['files']:
        if m.endswith('.trmtr'):
            continue
        dst = root / 'romfs' / m
        dst.parent.mkdir(parents=True, exist_ok=True)
        raw = (BAKE / 'romfs' / m).read_bytes()
        if m.endswith('/tr4003_00.trmsh'):
            raw, stripped = XN_vis.strip(raw)
        dst.write_bytes(raw)
        rows[m] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    assert stripped, 'bake LOD0 mesh carried no VisibilityShapes?'
    (root / f'{name}.json').write_text(json.dumps({'source': doc['source'], 'files': rows, 'masks': doc.get('masks'),
                                                   'built_on': 'xn-chars-all-03', 'from': [str(BAKE)],
                                                   'visibility_stripped': stripped}, indent=1), encoding='utf-8')
    print(root, len(rows), 'files; vis stripped', stripped)
