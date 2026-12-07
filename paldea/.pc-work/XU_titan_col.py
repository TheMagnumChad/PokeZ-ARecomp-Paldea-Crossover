"""XU: refined terrain colliders for the 7 Titan arena tiles only (XD request), as one slot job (static, no game).

Same three resumable stages as a region job (XU_terrain_col_slots.run): refine -> private/xu-terrain-col-titans,
world-col rebuild -> private/xu-world-col-titans, XU_col_rebase --check on vhn-85t3. 7 tiles in parallel
(~8 min/tile, one round) + world-col + check: ~25 min. Mount xu-terrain-col-titans then xu-world-col-titans after
xu-world-col-03. Superseded tile by tile when region jobs r01/r02/r12/r21/r22 land (same accuracy rule, same bytes
for these tiles): unmount the titans layers then.
    XU_titan_col.py spec   -> D:/Games/Paldea/temp/xu/slots/xu-tcol-titans-spec.json (refuses overwrite; not queued)
    XU_titan_col.py run    -> the slot command
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XU_terrain_col_slots as S  # noqa: E402

# Klawf 06_03; Bombirdier 01_04; Orthworm 07_05 + 08_06; Iron Treads 01_05; Dondozo/Tatsugiri 03_07 + 02_08
TILES = ['01_04', '01_05', '02_08', '03_07', '06_03', '07_05', '08_06']
LABEL = 'xu-tcol-titans'


def run():
    S.regions = lambda c: {'titans': TILES}
    return S.run('titans')


def spec():
    p = S.OUT / f'{LABEL}-spec.json'
    if p.exists():
        raise SystemExit(f'{p} exists: choose a new label')
    s = {'label': LABEL,
         'purpose': ('XU static slot job (no game): terrain colliders refined to the accuracy rule (walkable 2 cm, rest '
                     f'0.10 m) for the 7 Titan arena tiles ({", ".join(TILES)}) -> private/xu-terrain-col-titans; then '
                     'xu-world-col-titans for their world-col tiles and XU_col_rebase --check on vhn-85t3 (fails unless '
                     f'all pass). {S.WORKERS} workers, byte-identical for any N; resumable per stage. ~25 min. Mount '
                     'xu-terrain-col-titans then xu-world-col-titans after xu-world-col-03; drop them once region jobs '
                     'r01/r02/r12/r21/r22 land.'),
         'cwd': str(HERE).replace('\\', '/'), 'timeout_seconds': 3600, 'env': {'PYTHONIOENCODING': 'utf-8'},
         'command': [S.PY, '-B', str(HERE / 'XU_titan_col.py').replace('\\', '/'), 'run']}
    p.write_text(json.dumps(s, indent=1))
    print(p.as_posix())


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['spec']:
        spec()
    elif a == ['run']:
        raise SystemExit(run())
    else:
        raise SystemExit(__doc__)
