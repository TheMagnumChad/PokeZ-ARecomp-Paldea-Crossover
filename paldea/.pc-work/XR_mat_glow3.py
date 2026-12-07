"""XR20: xr-mat-glow-03 = xr-mat-glow-02 (XR_mat_glow2) + the SV glow VALUES (XR_w12_mats.fix_material: emission layer
intensities/colours) on every port material this layer writes, applied before the shader swap.
Why: the ride form pm1103_12_00 is not in the store pin, so xr-w12-mats-01 never restored its values. body_e (SV
Standard, EmissionIntensityLayer1-4 = 1.0) and body_d_03 (InsideEmissionParallaxTransparent, no stock match) came out
unlit. On an install, the glow layer reads the raw -02 mod and mounts after xr-w12-mats-*-inst, so it would also
overwrite the restored values. fix_material is idempotent: files the W12 mats pass already fixed (pm1103_11_00,
pm1027_00_00) come out byte-identical to glow-02.
  XR_owned.py --sub xr-mat-glow-01=xr-mat-glow-03 XR_mat_glow3.py     (Codex python)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_mat_glow2 as G2  # noqa: E402  (glow-02 settings: + ride form, GK stack fallback)
import XR_w12_mats as MT  # noqa: E402

G, MC = G2.G, G2.G.MC
_mats = MC.mats


def mats(p):
    j = _mats(p)
    p = Path(p)
    if p.suffix != '.trmtr' or p.is_relative_to(MC.SV) or p.is_relative_to(MC.ZA):
        return j                                             # SV source or stock template: unchanged
    svp = MC.SV / p.parent.parent.name / p.parent.name / p.name
    if svp.is_file():
        sv = {m['Name']: m for m in _mats(svp)['Materials']}
        for m in j['Materials']:
            if m['Name'] in sv:
                MT.fix_material(m, sv[m['Name']])
    return j


MC.mats = mats

if __name__ == '__main__':
    G.build('e')
