"""W24 v3 preview helper: approximate the authored .trssp spring chains on a clip, so the static previews can show
hair secondary motion (before = v2 rigid hair, after = v3 chains). This is NOT Z-A's solver: a plain verlet spring
chain (stiffness toward the animated pose, drag, gravity, length constraint, sphere colliders from the .trssp)
standing in for it. Native frames decide (visual quality bar).

    W24_springsim.py <char .trskl> <clip .tranm> <.trssp> <out .tranm>   -> clip with the chain joints simulated
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
import W24_secondary as S  # noqa: E402
import W24_tranm as T  # noqa: E402

STIFF, DRAG, GRAV = 0.12, 0.35, 9.8 * 0.35


def _from_to(a, b):
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    c = np.cross(a, b)
    d = float(np.dot(a, b))
    if d < -0.9999:
        return np.array([1.0, 0.0, 0.0, 0.0])
    q = np.array([c[0], c[1], c[2], 1.0 + d])
    return q / np.linalg.norm(q)


def simulate(rig, anim, ssp, warm=30):
    n = max(int(anim.frames), 1)
    fps = max(int(anim.fps), 1)
    dt = 1.0 / fps
    lt, lq = T.evaluate(rig, anim, n)
    chains = [[(j[0], j.get(1, 0)) for j in c.get(1, [])] for c in ssp.get(7, [])]
    colliders = [(c[2], np.array(c.get(3, (0, 0, 0))), float(c.get(5, 0.05))) for c in ssp.get(8, [])]
    rwt, rwq = S.rest_world(rig)
    sim = {}
    for ch in chains:
        for i, (name, pidx) in enumerate(ch):
            j = rig.index[name]
            kids = [rig.index[c] for c, p in ch if p == i and c != name]
            if kids:
                tail_world = rwt[kids[0]] - rwt[j]
            else:
                par = rig.parent[j]
                tail_world = (rwt[j] - rwt[par]) if par >= 0 else np.array([0, -0.05, 0.0])
            tail_local = T.qrot(T.qinv(rwq[j])[None], tail_world[None])[0]
            sim[name] = {'idx': j, 'tail': tail_local, 'len': float(np.linalg.norm(tail_local)), 'cur': None,
                         'prev': None}
    order = [name for ch in chains for name, _ in ch]
    out_q = lq.copy()
    frames = list(range(n))
    seq = [0] * warm + frames                               # settle at frame 0 first
    for step, f in enumerate(seq):
        lqf = out_q[f].copy()
        lqf[[sim[k]['idx'] for k in order]] = lq[f][[sim[k]['idx'] for k in order]]
        wt, wq = rig.world(lt[f][None], lqf[None])
        wt, wq = wt[0], wq[0]
        for name in order:
            s = sim[name]
            j = s['idx']
            par = rig.parent[j]
            pq = wq[par] if par >= 0 else np.array([0, 0, 0, 1.0])
            jw_q = T.qmul(pq[None], lqf[j][None])[0]
            head = wt[j]
            target = head + T.qrot(jw_q[None], s['tail'][None])[0]
            if s['cur'] is None:
                s['cur'], s['prev'] = target.copy(), target.copy()
            vel = (s['cur'] - s['prev']) * (1 - DRAG)
            nxt = s['cur'] + vel + (target - s['cur']) * STIFF + np.array([0, -GRAV * dt * dt, 0])
            d = nxt - head
            nxt = head + d / max(np.linalg.norm(d), 1e-9) * s['len']
            for bone, off, rad in colliders:
                b = rig.index.get(bone)
                if b is None:
                    continue
                c = wt[b] + T.qrot(wq[b][None], off[None])[0]
                v = nxt - c
                dist = np.linalg.norm(v)
                if dist < rad:
                    nxt = c + v / max(dist, 1e-9) * rad
                    d = nxt - head
                    nxt = head + d / max(np.linalg.norm(d), 1e-9) * s['len']
            s['prev'], s['cur'] = s['cur'], nxt
            dq = _from_to(target - head, nxt - head)
            new_w = T.qmul(dq[None], jw_q[None])[0]
            lqf[j] = T.qmul(T.qinv(pq)[None], new_w[None])[0]
            wq[j] = new_w
            # children of j inherit: recompute world below j lazily by refreshing the whole pose
            wt2, wq2 = rig.world(lt[f][None], lqf[None])
            wt, wq = wt2[0], wq2[0]
        if step >= warm:
            out_q[f] = lqf
    return lt, out_q, n, fps


def write(rig, anim, lt, lq, n, fps):
    tracks = []
    for i, name in enumerate(rig.names):
        r, t = lq[:, i], lt[:, i]
        ch = {'s': (None, rig.s[i][None])}
        ch['r'] = (None, r[:1]) if np.allclose(r, r[:1], atol=1e-5) else (list(range(n)), r)
        ch['t'] = (None, t[:1]) if np.allclose(t, t[:1], atol=1e-5) else (list(range(n)), t)
        tracks.append((name, ch))
    return T.write_tranm(n, fps, anim.loop, tracks)


if __name__ == '__main__':
    import za_trinity as zt
    skl, clip, ssp, out = sys.argv[1:5]
    rig = T.Rig(zt.Skeleton(skl))
    anim = zt.Animation(clip)
    lt, lq, n, fps = simulate(rig, anim, S.decode(Path(ssp).read_bytes(), 'ssp_root'))
    Path(out).write_bytes(write(rig, anim, lt, lq, n, fps))
    print('wrote', out, n, 'frames')
