"""XU: general throw re-time onto the frame where the game lets go of the ball (throw-02's rule, any pack).

Given a pre-retime SV throw on the character rig (SV timing), the clip frame N where the game detaches the ball
(measured: vhn-86xu1 ~55; confirm with vhn-88xu3), and the SV toss trough (or None):
  rel_pose = SV hand-speed peak - 2 (hand whipping forward; Nemona: SV 70)
  start    = max(rel_pose - (N - 25), trough)        wind-up at 1x, beginning after any toss
  fade_end = N - (rel_pose - start); fade_start = fade_end - 10
  clip [0, fade_start]        <- SV min(c, 15)       standing set-up (before SV toss onsets f15-19), held if longer
  clip [fade_start, fade_end] <- crossfade SV(min(fade_start, 15)) -> SV(start)
  clip [fade_end, N]          <- SV [start, rel_pose] at 1x
  clip [N, N + n-1-rel_pose]  <- SV follow-through at 1x
knots() = the same map as a pure time map, for the face (.tracm) and event (.traef) files.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W24_secondary as S  # noqa: E402
import W24_tranm as T  # noqa: E402


# Per-pack exceptions (XU_refused_plot.py, refused-throws.png): 'asis' = not a throw (slow present-the-ball pose):
# SV clip unchanged; 'shift' = no toss, play SV at 1x with the release pose on N; ('hand', joint) = other throwing hand.
OVERRIDES = {'tr0000_primitive-tr0000_00': {'mode': 'asis'}, 'tr0020_future-tr0020_00': {'mode': 'asis'},
             'tr1020_camera-tr1020_00': {'hand': 'left_hand'}, 'tr1310_scaryf-tr1310_00': {'mode': 'shift'}}


def plan(rig, raw, N, trough, hand='right_hand', mode='map'):
    n, _, _, peak, _ = S.release_frame(rig, raw, hand=hand)
    rel_pose = max(peak - 2, 1)
    if mode == 'asis':
        return {'sv_frames': n, 'sv_peak': peak, 'rel_pose': N, 'start': 0, 'fade_start': 0, 'fade_end': 0, 'N': N,
                'n_out': n, 'mode': mode, 'hand': hand}
    start = rel_pose - (N - 25)
    if trough is not None and trough > start and mode == 'map':
        start = trough
    if mode == 'shift':
        start = rel_pose - N
    start = max(start, 0)
    fade_end = N - (rel_pose - start)
    fade_start = max(fade_end - 10, 0)
    assert 0 <= fade_start <= fade_end <= N, (fade_start, fade_end, N)
    return {'sv_frames': n, 'sv_peak': peak, 'rel_pose': rel_pose, 'start': start, 'fade_start': fade_start,
            'fade_end': fade_end, 'N': N, 'n_out': N + (n - 1 - rel_pose) + 1, 'mode': mode, 'hand': hand}


def knots(p):
    """(clip knots, SV knots) for np.interp(clip <- SV) style maps."""
    a = min(p['fade_start'], 15)
    return ([0.0, float(p['fade_start']), float(p['fade_end']), float(p['N']), float(p['n_out'] - 1)],
            [0.0, float(a), float(p['start']), float(p['rel_pose']), float(p['sv_frames'] - 1)])


def resample(rig, raw, p):
    a = S._anim(raw)
    n = int(a.frames)
    lt, lq = T.evaluate(rig, a, n)

    def at(t):
        i0 = int(np.clip(np.floor(t), 0, n - 1)); i1 = min(i0 + 1, n - 1); f = t - i0
        qb = lq[i1].copy(); fl = (lq[i0] * qb).sum(-1) < 0; qb[fl] = -qb[fl]
        q = lq[i0] * (1 - f) + qb * f
        return lt[i0] * (1 - f) + lt[i1] * f, q / np.linalg.norm(q, axis=-1, keepdims=True)

    N, fs, fe = p['N'], p['fade_start'], p['fade_end']
    nt = np.zeros((p['n_out'],) + lt.shape[1:]); nq = np.zeros((p['n_out'],) + lq.shape[1:])
    for c in range(p['n_out']):
        if c <= fs:
            t, q = at(float(min(c, 15)))
        elif c < fe:
            w = (c - fs) / (fe - fs); w = w * w * (3 - 2 * w)
            ta, qa = at(float(min(fs, 15))); tb, qb = at(float(p['start']))
            fl = (qa * qb).sum(-1) < 0; qb = qb.copy(); qb[fl] = -qb[fl]
            t = ta * (1 - w) + tb * w
            q = qa * (1 - w) + qb * w; q /= np.linalg.norm(q, axis=-1, keepdims=True)
        else:
            t, q = at(float(p['start'] + (c - fe)))
        nt[c], nq[c] = t, q
    tracks = []
    for i, name in enumerate(rig.names):
        if name not in set(a.tracks):
            continue
        r, tt = nq[:, i], nt[:, i]
        ch = {'s': (None, rig.s[i][None])}
        ch['r'] = (None, r[:1]) if np.allclose(r, r[:1], atol=1e-5) else (list(range(p['n_out'])), r)
        ch['t'] = (None, tt[:1]) if np.allclose(tt, tt[:1], atol=1e-5) else (list(range(p['n_out'])), tt)
        tracks.append((name, ch))
    out = T.write_tranm(p['n_out'], int(a.fps), a.loop, tracks)
    if p.get('mode', 'map') != 'asis':
        got = S.release_frame(rig, out, hand=p.get('hand', 'right_hand'))[3]
        assert abs(got - (N + 2)) <= 3, (got, N)                 # hand peak lands just after the release pose
    return out


if __name__ == '__main__':
    # self-check on Nemona: N=55 -> wind-up from the post-toss trough (SV 44), release pose SV 70 on clip 55
    import XU_nemona_throw as X
    import XU_throw_poststep as P
    rig = S.rig_of(X.SKL.read_bytes())
    sv = X.SV.read_bytes()
    n, _, _, rel, _ = S.release_frame(rig, sv)
    p = plan(rig, sv, 55, P.toss_start(rig, sv, rel))
    out = resample(rig, sv, p)
    print(p, len(out))
