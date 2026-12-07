"""XU: horizontal-ray wall test for door-check.tsv (finishes the gym doors' facing; vertical rays can't see walls).

For each door row with an arrival point (1 m out along the door's yaw), cast horizontal rays at 0.6, 1.0 and 1.4 m above
the arrival ground, on the mounted colliders (col-index-v2):
  back:   arrival -> door, up to 2.5 m: must hit the facade (the door plane is ~1 m away)
  front:  arrival -> outward, up to 3 m: must be clear (nothing the player would spawn facing into)
  side:   +-90 deg, up to 1.0 m: clear (not wedged in a recess)
facing_ok = every back ray hits within 0.3..2.5 m and no front ray hits. Reversed facing shows as front hits ~1 m.
Rewrites door-check.tsv with the columns wall_back_m, wall_front_m, side_min_m, facing (the old file kept as
door-check-r39.tsv).
"""
import ast, json, math, shutil, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XU_npc_heights4 as N4  # noqa: E402
import XU_court_heights as H  # noqa: E402

TSV = Path('D:/Games/Paldea/temp/xu/door-check.tsv')
OLD = Path('D:/Games/Paldea/temp/xu/door-check-r39.tsv')
_IDX = {}
AREAZERO = Path('D:/Games/Paldea/temp/xu/col-index-areazero.json')     # XU_ground_regions; crater base doors (a_w23_i*) use it


def tris_near(x, y, z, r, index=None):
    index = index or N4.INDEX2
    if index not in _IDX:
        d = json.loads(Path(index).read_text()); keys = list(d); b = np.array([d[k] for k in keys])
        _IDX[index] = (keys, b[:, :3], b[:, 3:])
    keys, lo, hi = _IDX[index]
    m = (lo[:, 0] <= x + r) & (hi[:, 0] >= x - r) & (lo[:, 2] <= z + r) & (hi[:, 2] >= z - r) & \
        (lo[:, 1] <= y + r) & (hi[:, 1] >= y - r)
    ts = [H.col_tris(Path(keys[i])) for i in np.nonzero(m)[0]]
    return np.concatenate(ts) if ts else np.zeros((0, 3, 3))


def ray(t, o, d, far):
    """Nearest hit distance along unit d from o (Moller-Trumbore, both faces), or None."""
    if not len(t):
        return None
    e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    p = np.cross(d, e2)
    det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-9
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - t[:, 0]
    u = (s * p).sum(1) * inv
    q = np.cross(s, e1)
    v = (q * d).sum(1) * inv
    dist = (q * e2).sum(1) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (dist > 1e-4) & (dist <= far)
    return round(float(dist[hit].min()), 2) if hit.any() else None


def probe(arr, yaw, index=None):
    x, y, z = arr
    t = tris_near(x, y + 1, z, 4, index)
    out = np.array([math.sin(yaw), 0, math.cos(yaw)])
    side = np.array([out[2], 0, -out[0]])
    back, front, sides = [], [], []
    for h in (0.6, 1.0, 1.4):
        o = np.array([x, y + h, z])
        back.append(ray(t, o, -out, 2.5))
        front.append(ray(t, o, out, 3.0))
        sides += [ray(t, o, side, 1.0), ray(t, o, -side, 1.0)]
    ok = all(b is not None and b >= 0.3 for b in back) and all(f is None for f in front)
    sm = min([s for s in sides if s is not None], default=None)
    return back, front, sm, ok


def main():
    if not OLD.exists():
        shutil.copyfile(TSV, OLD)
    rows = OLD.read_text(encoding='utf-8').rstrip('\n').split('\n')
    head = rows[0].split('\t')
    ia, iy = head.index('arrival_1m'), head.index('true_yaw_rad')
    out = ['\t'.join(head + ['wall_back_m', 'wall_front_m', 'side_min_m', 'facing'])]
    for r in rows[1:]:
        c = r.split('\t') + [''] * (len(head) - len(r.split('\t')))
        try:
            arr, yaw = ast.literal_eval(c[ia]), float(c[iy])
        except (ValueError, SyntaxError):
            out.append('\t'.join(c + ['', '', '', 'no arrival']))
            continue
        b, f, s, ok = probe(arr, yaw, AREAZERO if 'a_w23_i' in r else None)
        out.append('\t'.join(c + [str(b), str(f), str(s), 'ok' if ok else ('REVERSED?' if any(x is not None and x < 1.5 for x in f) and not any(b) else 'check')]))
    TSV.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(TSV, len(out) - 1)


if __name__ == '__main__':
    main()
