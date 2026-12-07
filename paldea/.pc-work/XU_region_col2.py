"""XU r42: tcol2 twins of the five queued collider jobs (xu-tcol-r10/r11/r20/r01: timeout 4140 > lint 3600, and
xu-tcol-titans), all with the animated-object colliders (signposts-plus-anim.tsv, as XU_region_col for the rest).
Same stages, same layer names as the originals (xu-terrain-col-X / xu-world-col-X), so each twin REPLACES its
original in the queue. Estimates stay ~23-25 min (5-9 tiles in one parallel round), so none is split.
    XU_region_col2.py specs        -> D:/Games/Paldea/temp/xu/slots/xu-tcol2-{r10,r11,r20,r01,titans}-spec.json
    XU_region_col2.py run RXY|titans
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XU_region_col as RC  # noqa: E402
import XU_terrain_col_slots as S  # noqa: E402
import XU_titan_col as TC  # noqa: E402

JOBS = ['r10', 'r11', 'r20', 'r01', 'titans']


def run(r):
    S.SIGNPOSTS = RC.MERGED
    if r == 'titans':
        S.regions = lambda c: {'titans': TC.TILES}
    return S.run(r)


def specs():
    out = []
    for r in JOBS:
        old = json.loads((S.OUT / f'xu-tcol-{r}-spec.json').read_text())
        p = S.OUT / f'xu-tcol2-{r}-spec.json'
        if p.exists():
            raise SystemExit(f'{p} exists: choose a new label')
        s = dict(old, label=f'xu-tcol2-{r}', timeout_seconds=3600,
                 purpose=old['purpose'].replace('XU static slot job', 'XU static slot job (r42 twin: + animated-object '
                                                'colliders via signposts-plus-anim.tsv; mount xu-world-col-anim01 '
                                                'before the world-col layer below)') + f' REPLACES queued xu-tcol-{r}.',
                 command=[S.PY, '-B', str(HERE / 'XU_region_col2.py').replace('\\', '/'), 'run', r])
        p.write_text(json.dumps(s, indent=1))
        out.append(f'xu-tcol-{r} -> {p.as_posix()}')
    print('\n'.join(out))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['specs']:
        specs()
    elif len(a) == 2 and a[0] == 'run' and a[1] in JOBS:
        raise SystemExit(run(a[1]))
    else:
        raise SystemExit(__doc__)
