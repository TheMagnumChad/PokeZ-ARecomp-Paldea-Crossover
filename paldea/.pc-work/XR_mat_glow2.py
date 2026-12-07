"""XR18: xr-mat-glow-02 = xr-mat-glow-01 (XR_mat_glow.py class e, unchanged) + Miraidon's RIDE form pm1103_12_00.
SV's ride form glows like the battle form: body_d_00/01/02 InsideEmissionParallax (+ body_d_03 ...Transparent, which
has no stock match and is skipped, as body_d_02 of pm1103_11_00 is). W12 has no ride form; it is served by
GK/w12-gk-01 (byte-identical to vp-overlays/xd-ride-cv01, sha 462ae59e), so that layer is appended to the read stack
(lowest priority: it only serves folders the W12 stack lacks) and the glow layer must mount AFTER GK/w12-gk-01 and
xd-ride-cv01 (whole-file trmtr).
  XR_owned.py --sub xr-mat-glow-01=xr-mat-glow-02 XR_mat_glow2.py     (Codex python; needs cryptography for the SV read)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_mat_glow as G  # noqa: E402

G.STACK.append(G.PRIV / 'GK/w12-gk-01/romfs')
G.E_SET['pm1103_12_00'] = None

if __name__ == '__main__':
    G.build('e')
