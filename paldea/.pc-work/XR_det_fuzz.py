"""XR21: fuzz test for the deterministic look-at writers (XR_w12_eyes2). The skeleton world matrices (the only
interpreter-dependent input; measured Blender vs Codex spread <= 2.2e-16 absolute) are perturbed per element by a random
+-K ulps (default K = 1e4, i.e. ~1e4x the observed spread) on every call; the output bytes must stay identical to the
unperturbed run in every trial. Control: the same perturbation through v1 (no rounding) must change bytes.
  XR_det_fuzz.py [TRIALS] [K]     -> D:/Games/Paldea/temp/xr/xr21/fuzz.json"""
import hashlib, json, shutil, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
W12_env._stub_pil()
import XR_w12_cfg as X  # noqa: E402
import XR_lookat_joint as LJ  # noqa: E402
V1_EYES, V1_LJ = X.eyes, LJ.build
import XR_w12_eyes2 as E2  # noqa: E402  (patches X.eyes, LJ.build)

PIN = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data')
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
EYES = ['pm1016_00_00', 'pm1013_00_00', 'pm0235_00_00']      # 2 starters + one of the 41 v1-differing folders
LJS = 'pm1049_00_00'                                          # the 1 lookat_joint folder that differed
RNG = np.random.default_rng(20261205)
K = [0.0]
_wm = X.Skeleton.world_matrices


def world_matrices(self):
    out = _wm(self)
    if K[0]:
        out = [m + RNG.integers(-int(K[0]), int(K[0]) + 1, m.shape) * np.spacing(np.abs(m)) for m in out]
    return out


X.Skeleton.world_matrices = world_matrices


def eyes_bytes(g, fn):
    d = PIN / g[:6] / g
    return hashlib.sha256(fn((d / f'{g}_base.tralk').read_bytes(), X.Skeleton(str(d / f'{g}.trskl')))[0]).hexdigest()


def lj_bytes(fn):
    rep = PRIV.parent.parent / 'temp/xr/xr21/lj-report-1049.json'
    rep.write_text(json.dumps({LJS: {'eyes': 'no tralk/head'}}))
    X.S = PIN
    name = 'xr-fuzz-lj'
    from XR_w12_postset2 import unview, is_junction
    if (PRIV / name).exists():
        assert not is_junction(PRIV / name); unview(PRIV / name)
    out = fn(name, base='xr-w12-lookat-all-01', report=str(rep))
    h = hashlib.sha256((out / f'romfs/ik_pokemon/data/{LJS[:6]}/{LJS}/{LJS}_base.tralk').read_bytes()).hexdigest()
    assert not is_junction(out); unview(out)
    return h


def main(trials, k):
    res = {'K_ulps': k, 'trials': trials}
    for label, ef, lf in (('v2', X.eyes, LJ.build), ('v1', V1_EYES, V1_LJ)):
        K[0] = 0
        ref = {g: eyes_bytes(g, ef) for g in EYES}
        ref[LJS] = lj_bytes(lf)
        changed = {g: 0 for g in ref}
        K[0] = k
        for t in range(trials):
            for g in EYES:
                changed[g] += eyes_bytes(g, ef) != ref[g]
            if t < max(1, trials // 10):                      # the joint writer copies the base layer: fewer trials
                changed[LJS] += lj_bytes(lf) != ref[LJS]
        res[label] = {'trials_with_changed_bytes': changed}
        print(label, changed)
    Path('D:/Games/Paldea/temp/xr/xr21/fuzz.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    a = sys.argv[1:]
    main(int(a[0]) if a else 200, float(a[1]) if len(a) > 1 else 1e4)
