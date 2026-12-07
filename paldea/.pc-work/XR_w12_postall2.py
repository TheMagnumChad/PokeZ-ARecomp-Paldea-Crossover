"""XR19: XR_w12_postall.py (unchanged) with the deterministic look-at writer XR_w12_eyes2 (rounds the look-at floats it
writes to 1e-6, so numpy 1.26 (Blender) and 2.3 (Codex) give the same bytes). Same arguments as XR_w12_postall."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_w12_eyes2  # noqa: E402,F401
import XR_w12_postall as PA  # noqa: E402

if __name__ == '__main__':
    PA.main(sys.argv[1:])
