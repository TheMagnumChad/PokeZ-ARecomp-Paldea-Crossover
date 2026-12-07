"""XN round 40: test builds of XN wrappers may write only under D:/Games/Paldea/temp/xn/ (scratch --root)."""
from pathlib import Path

SCRATCH = Path('D:/Games/Paldea/temp/xn').resolve()


def scratch(root):
    """Return root as a Path if it is under D:/Games/Paldea/temp/xn/, else refuse."""
    p = Path(root).resolve()
    if p != SCRATCH and SCRATCH not in p.parents:
        raise SystemExit(f'XN guard: test output {p} is outside {SCRATCH}')
    return p
