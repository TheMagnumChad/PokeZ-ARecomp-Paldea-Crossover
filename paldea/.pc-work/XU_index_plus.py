"""XU: col-index-v2 plus newer collider layers mounted on top (same relative path -> the later layer wins).
    XU_index_plus.py OUT.json LAYER...   e.g. col-index-v2-anim01.json xu-world-col-anim01
"""
import json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XA_col_attr as A  # noqa: E402
import XU_npc_heights4 as N4  # noqa: E402


def main(out, layers):
    d = json.loads(N4.INDEX2.read_text())
    rel = {k.split('/romfs/', 1)[-1]: k for k in d}
    for lay in layers:
        root = N4.PRIV / lay / 'romfs'
        for f in root.glob('field_graphic/**/*.trcol'):
            r = f.relative_to(root).as_posix()
            if r in rel:
                d.pop(rel[r], None)
            v = np.array(A.block_verts(f.read_bytes()))
            d[f.as_posix()] = [round(float(x), 3) for x in (*v.min(0), *v.max(0))]
            rel[r] = f.as_posix()
    Path(out).write_text(json.dumps(d))
    print(out, len(d))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
