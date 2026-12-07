"""XU: Paldea region collider jobs, twin runner (round 41): XU_terrain_col_slots.run with the animated-object colliders.

Identical to a region job (refine -> world-col rebuild -> rebase check, same layer names xu-terrain-col-rXY /
xu-world-col-rXY) except stage 2 reads signposts-plus-anim.tsv (VY's signposts + XU_anim_col rows: Glaseado gym,
Montenevera bridge, 60 street lamps that W4C drops for being animated) instead of VY's signposts alone. Regions
without anim rows build the same bytes as the original jobs.
Mount: xu-world-col-anim01 BEFORE a region's xu-world-col-rXY (the region's part scenes win; anim01 still supplies
its non-world-col tiles 06_06 07_05 07_06 08_06).
    XU_region_col.py specs   -> D:/Games/Paldea/temp/xu/slots/xu-tcol2-rXY-spec.json for every region not yet queued,
                                plus r21 (queued as xu-tcol-r21: swap it for xu-tcol2-r21), and order-r41.txt
    XU_region_col.py run RXY -> the slot command
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XU_terrain_col_slots as S  # noqa: E402

MERGED = 'D:/Games/Paldea/temp/xu/signposts-plus-anim.tsv'
QUEUED = ['r10', 'r11', 'r20', 'r21', 'r01']          # + xu-tcol-titans (lead-q2, 2026-12-04)
# the order a player reaches them after the queued south/west/east regions: Medali / Montenevera / Glaseado and the
# Dondozo lake (r12), Orthworm's north-east (r22), Alfornada (r00), the west coast / Tatsugiri (r02), then the north
# rim (r13 r23 r03) and the east sea edge (r31 r32 r30 r33)
ORDER = ['r21', 'r12', 'r22', 'r00', 'r02', 'r13', 'r23', 'r03', 'r31', 'r32', 'r30', 'r33']


def run(r):
    S.SIGNPOSTS = MERGED
    return S.run(r)


def specs():
    reg = S.regions(S.counts())
    paths = []
    for r in ORDER:
        old = json.loads((S.OUT / f'xu-tcol-{r}-spec.json').read_text())
        p = S.OUT / f'xu-tcol2-{r}-spec.json'
        if p.exists():
            raise SystemExit(f'{p} exists: choose a new label')
        s = dict(old, label=f'xu-tcol2-{r}', timeout_seconds=min(3600, old['timeout_seconds']),
                 purpose=old['purpose'].replace('XU static slot job', 'XU static slot job (r41 twin: + animated-object '
                                                'colliders via signposts-plus-anim.tsv; mount xu-world-col-anim01 '
                                                'before the region world-col layer)') +
                 (' REPLACES queued xu-tcol-r21.' if r in QUEUED else ''),
                 command=[S.PY, '-B', str(HERE / 'XU_region_col.py').replace('\\', '/'), 'run', r])
        assert reg[r], r
        p.write_text(json.dumps(s, indent=1))
        paths.append(p.as_posix())
    (S.OUT / 'order-r41.txt').write_text('\n'.join(paths) + '\n')
    print('\n'.join(paths))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['specs']:
        specs()
    elif len(a) == 2 and a[0] == 'run':
        raise SystemExit(run(a[1]))
    else:
        raise SystemExit(__doc__)
