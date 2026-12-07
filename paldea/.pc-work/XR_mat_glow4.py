"""XR21: xr-mat-glow-04 = xr-mat-glow-03 (XR_mat_glow3: Miraidon battle + ride, Rabsca, with SV glow values) + the 8 Iron
Paradox species' inner-glow parts (SV InsideEmissionParallax -> stock Z-A InsideEmissionParallax where SV's switch set
equals a stock one: the stock template is the Mega glow material, as glow-01 did for Miraidon). Materials whose set
matches no stock material, or whose texture slots differ, are skipped and listed in the TSV (Iron Treads body_c is known).
  XR_owned.py --sub xr-mat-glow-01=xr-mat-glow-04 XR_mat_glow4.py     (Codex python)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_mat_glow3 as G3  # noqa: E402

IRON = ['pm1090_00_00', 'pm1091_00_00', 'pm1092_00_00', 'pm1093_00_00', 'pm1094_00_00', 'pm1095_00_00', 'pm1096_00_00', 'pm1097_00_00']
for f in IRON:
    G3.G.E_SET[f] = None

if __name__ == '__main__':
    G3.G.build('e')
