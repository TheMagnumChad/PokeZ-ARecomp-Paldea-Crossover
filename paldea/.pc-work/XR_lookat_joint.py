"""XR: look-at axis fix keyed on the joint each look entry drives (W12 ports whose look-at drives waist/spine/neck
instead of 'head', which XR_w12_cfg skips): entry fields 6/7 = world forward/up at rest in THAT joint's frame,
in place. Writes xr-w12-lookat-all-02 = xr-w12-lookat-all-01 + these. Usage: XR_lookat_joint.py NAME"""
import hashlib, json, math, shutil, struct, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_w12_cfg as X  # noqa: E402
from za_trinity import Skeleton  # noqa: E402

def build(name, base='xr-w12-lookat-all-01', report='D:/Games/Paldea/temp/XR-cfg-all-report.json'):
    R0 = Path('D:/Games/Paldea/pc-agent-20261114/private')
    out = R0 / name
    assert not out.exists(), out
    shutil.copytree(R0 / base / 'romfs', out / 'romfs')
    cfg = json.load(open(report))
    fixed = []
    for g in [g for g, v in cfg.items() if v.get('eyes') == 'no tralk/head']:
        raw = (X.S / g[:6] / g / (g + '_base.tralk')).read_bytes()
        sk = Skeleton(str(X.S / g[:6] / g / (g + '.trskl')))
        W = sk.world_matrices()
        d = bytearray(raw)
        v = X.field(d, X.root(d), 4)
        v += struct.unpack_from('<I', d, v)[0]
        worst = 0.0
        for i in range(struct.unpack_from('<I', d, v)[0]):
            a = v + 4 + 4 * i
            t = a + struct.unpack_from('<I', d, a)[0]
            p0, p4, p6, p7 = (X.field(d, t, k) for k in (0, 4, 6, 7))
            if not p0 or (p4 and d[p4] != 0) or not p6 or not p7:
                continue
            s = p0 + struct.unpack_from('<I', d, p0)[0]
            j = bytes(d[s + 4:s + 4 + struct.unpack_from('<I', d, s)[0]]).decode()
            if j not in sk.index:
                continue
            R = W[sk.index[j]][:3, :3]
            fwd, up = R.T @ np.array([0, 0, 1.0]), R.T @ np.array([0, 1.0, 0])
            old = np.array(struct.unpack_from('<3f', d, p6))
            worst = max(worst, math.degrees(math.acos(max(-1, min(1, float(old @ fwd) / (np.linalg.norm(old) or 1))))))
            struct.pack_into('<3f', d, p6, *map(float, fwd))
            struct.pack_into('<3f', d, p7, *map(float, up))
        if worst > 5:
            mem = 'ik_pokemon/data/%s/%s/%s_base.tralk' % (g[:6], g, g)
            (out / 'romfs' / mem).parent.mkdir(parents=True, exist_ok=True)
            (out / 'romfs' / mem).write_bytes(bytes(d))
            fixed.append((g, round(worst, 1)))
    man = {}
    for p in sorted((out / 'romfs').rglob('*.tralk')):
        b = p.read_bytes()
        man[p.relative_to(out / 'romfs').as_posix()] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    (out / (name + '.json')).write_text(json.dumps({'source': 'xr-w12-lookat-all-01 + driven-joint axis fix', 'files': man}, indent=1))
    print(name, 'files', len(man), '| added', len(fixed), fixed[:5])
    return out


if __name__ == '__main__':
    build(sys.argv[1])
