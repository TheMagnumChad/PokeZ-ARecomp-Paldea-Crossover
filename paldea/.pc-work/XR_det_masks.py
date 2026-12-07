"""XR20 test helper: XR_mat_masks_build.build('02' set) limited to the folders in argv[2] (comma list) by filtering its
folder scan; output private/argv[1]. Test only (interpreter-determinism check), not an install step."""
import pathlib, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
ONLY = set(sys.argv[2].split(','))
_glob = pathlib.Path.glob


def glob(self, pattern, *a, **k):
    r = _glob(self, pattern, *a, **k)
    return (p for p in r if p.parent.name in ONLY) if pattern == 'pm*/pm*_??_??/*.trmtr' else r


pathlib.Path.glob = glob
import XR_mat_masks_build as M  # noqa: E402
M.build(sys.argv[1], M.STACKS['-02'], False)
