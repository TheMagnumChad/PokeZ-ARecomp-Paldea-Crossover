"""XR19/XR20: deterministic look-at writers (v2 of XR_w12_cfg.eyes and XR_lookat_joint.build). Importing this module
replaces both: XR_w12_cfg.eyes (called by XR_w12_cfg.build for the starters and by XR_w12_cfg_all through X.eyes) and
XR_lookat_joint.build (called by XR_w12_postall as LJ.build).
Why: the look-at axes (fields 6, 7) and eye positions (18) come from the skeleton's world matrices (za_trinity
Skeleton.world_matrices, a chain of 4x4 numpy matmuls). Blender's numpy build gives different last-bit results from the
PyPI numpy builds (2.3.5 and 1.26.4 on CPython 3.12 agree with each other; XR20 det check), so v1 bytes depend on the
interpreter: 41 of 403 eyes files, 1 of 257 lookat_joint files.
Fix: every float these writers change is rounded to DECIMALS (1e-6, about 8 float32 ulps at 1.0, far below any
visible change; the real tilt components are 1e-5 and up) and -0.0 is folded to 0.0. Fields they do not change keep
the source bytes.
  import XR_w12_eyes2  (before running XR_w12_postall / XR_w12_cfg* / XR_lookat_joint)"""
import json, hashlib, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
W12_env._stub_pil()                    # Blender python has no Pillow (imported first by XR_w12_postall2 / --eyes2)
import XR_w12_cfg as X  # noqa: E402
import XR_lookat_joint as LJ  # noqa: E402

DECIMALS = 6
_eyes1, _lj1 = X.eyes, LJ.build


def _r(x):
    return round(x, DECIMALS) + 0.0


def rounded(out, src, keys=(6, 7, 18)):
    """Round, per look entry, each 3-float field in keys whose bytes differ from src (same layout: written in place)."""
    d, src = bytearray(out), bytes(src)
    v = X.field(d, X.root(d), 4)
    v += struct.unpack_from('<I', d, v)[0]
    for i in range(struct.unpack_from('<I', d, v)[0]):
        a = v + 4 + 4 * i
        t = a + struct.unpack_from('<I', d, a)[0]
        for k in keys:
            p = X.field(d, t, k)
            if p and d[p:p + 12] != src[p:p + 12]:
                struct.pack_into('<3f', d, p, *[_r(x) for x in struct.unpack_from('<3f', d, p)])
    return bytes(d)


def eyes(raw, skel):
    out, done = _eyes1(raw, skel)
    return rounded(out, raw), done


def lj_build(name, *a, **k):
    out = _lj1(name, *a, **k)
    base = k.get('base', a[0] if a else 'xr-w12-lookat-all-01')
    for p in sorted((out / 'romfs').rglob('*.tralk')):
        rel = p.relative_to(out / 'romfs')
        b0 = out.parent / base / 'romfs' / rel
        if b0.is_file() and b0.read_bytes() == p.read_bytes():
            continue                                           # copied from the base layer unchanged
        g = p.parent.name
        p.write_bytes(rounded(p.read_bytes(), (X.S / g[:6] / g / (g + '_base.tralk')).read_bytes(), (6, 7)))
    mj = out / (name + '.json')
    m = json.loads(mj.read_text())
    m['files'] = {q.relative_to(out / 'romfs').as_posix(): {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
                  for q in sorted((out / 'romfs').rglob('*.tralk')) for b in [q.read_bytes()]}
    mj.write_text(json.dumps(m, indent=1))
    return out


X.eyes = eyes
LJ.build = lj_build
