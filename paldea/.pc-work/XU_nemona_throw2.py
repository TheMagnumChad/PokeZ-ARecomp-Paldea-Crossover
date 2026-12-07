"""XU: Nemona's throw v2 - SV release pose on the clip frame where the game actually lets go of the ball.

Measured in vhn-86xu1 (throw-01 mounted): her clip plays at ~1x (follow-through kick, clip f25-39, seen at f12490 ->
clip start ~f12455-12460); the ball is still in her hand at f12490 (clip ~f32), in the air at f12520 (clip ~f62),
sparkle f12550 -> the game detaches the ball at about clip frame 55 (+-8), not at the host hand peak f19 assumed by
W24. At f55 throw-01's hand is at hip height and slowing, so the ball dropped near her and Quaxly never showed.
v2 time map (body), 126 frames at 1x except the set-up:
  clip  0..15  <- SV  0..15   standing set-up (before SV's toss onset f15-19)
  clip 15..25  <- crossfade SV f15 pose -> SV f40 pose (skips the toss: hand stays low, knee comes up)
  clip 25..55  <- SV 40..70   wind-up at 1x; SV f70 = ball forward of the head, hand whipping forward (release pose)
  clip 55..125 <- SV 70..140  follow-through at 1x (SV's own)
.tracm (face curves) uses the same map as a pure time map (0->0, 15->15, 25->40, 55->70, 125->140).
    XU_nemona_throw2.py build -> private/xu-nemona-throw-02 ; --check
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W24_secondary as S  # noqa: E402
import W24_tranm as T  # noqa: E402
import XU_nemona_throw as X  # noqa: E402

NAME = 'xu-nemona-throw-02'
DETACH = 55                       # clip frame the game lets go (measured, vhn-86xu1)
SV_REL = 70                       # SV release pose
SET, FADE_END, SV_FADE_TO = 15, 25, 40
N_OUT = DETACH + (140 - SV_REL) + 1          # 126


def body(rig, raw):
    a = S._anim(raw)
    n = int(a.frames)
    lt, lq = T.evaluate(rig, a, n)
    nt = np.zeros((N_OUT,) + lt.shape[1:])
    nq = np.zeros((N_OUT,) + lq.shape[1:])

    def sample(t):
        i0 = int(np.clip(np.floor(t), 0, n - 1)); i1 = min(i0 + 1, n - 1); f = t - i0
        qb = lq[i1].copy(); flip = (lq[i0] * qb).sum(-1) < 0; qb[flip] = -qb[flip]
        q = lq[i0] * (1 - f) + qb * f
        return lt[i0] * (1 - f) + lt[i1] * f, q / np.linalg.norm(q, axis=-1, keepdims=True)

    for c in range(N_OUT):
        if c <= SET:
            t, q = sample(float(c))
        elif c < FADE_END:
            w = (c - SET) / (FADE_END - SET); w = w * w * (3 - 2 * w)
            ta, qa = sample(float(SET)); tb, qb = sample(float(SV_FADE_TO))
            flip = (qa * qb).sum(-1) < 0; qb = qb.copy(); qb[flip] = -qb[flip]
            t = ta * (1 - w) + tb * w
            q = qa * (1 - w) + qb * w; q /= np.linalg.norm(q, axis=-1, keepdims=True)
        else:
            t, q = sample(float(SV_FADE_TO + (c - FADE_END)))
        nt[c], nq[c] = t, q
    animated = set(a.tracks)
    tracks = []
    for i, name in enumerate(rig.names):
        if name not in animated:
            continue
        r, tt = nq[:, i], nt[:, i]
        ch = {'s': (None, rig.s[i][None])}
        ch['r'] = (None, r[:1]) if np.allclose(r, r[:1], atol=1e-5) else (list(range(N_OUT)), r)
        ch['t'] = (None, tt[:1]) if np.allclose(tt, tt[:1], atol=1e-5) else (list(range(N_OUT)), tt)
        tracks.append((name, ch))
    return T.write_tranm(N_OUT, int(a.fps), a.loop, tracks)


def build_files():
    rig = S.rig_of(X.SKL.read_bytes())
    sv = X.SV.read_bytes()
    tranm = body(rig, sv)
    tracm = X.retime_tracm((X.STORE / X.TRACM).read_bytes(), [0.0, 15.0, 25.0, 55.0, float(N_OUT - 1)],
                           [0.0, 15.0, 40.0, 70.0, 140.0], N_OUT)
    # checks: length, release where the game lets go, no toss before it
    n, _, _, rel, _ = S.release_frame(rig, tranm)
    y = X.hand_y(rig, tranm)
    assert n == N_OUT and DETACH <= rel <= DETACH + 3, (n, rel)
    assert y[:FADE_END + 5].max() < 0.25, y[:FADE_END + 5].max()          # SV toss peak is 0.36 m
    return {X.TRANM: tranm, X.TRACM: tracm}, {'frames': n, 'hand_peak': rel, 'pre_windup_hand_max': round(float(
        y[:FADE_END + 5].max()), 3)}


if __name__ == '__main__':
    files, rep = build_files()
    print(json.dumps(rep))
    if sys.argv[1:] == ['build']:
        out = X.PRIV / NAME
        if out.exists():
            raise SystemExit(f'{out} exists; refusing')
        for k, v in files.items():
            (out / 'romfs' / k).parent.mkdir(parents=True, exist_ok=True)
            (out / 'romfs' / k).write_bytes(v)
        (out / f'{NAME}.json').write_text(json.dumps({'source': 'XU_nemona_throw2.py (SV ballthrow01, release on f55)',
            'files': {k: {'bytes': len(v), 'sha256': hashlib.sha256(v).hexdigest()} for k, v in files.items()}},
            indent=1))
        print(out.as_posix())
    elif sys.argv[1:] != ['--check']:
        raise SystemExit(__doc__)
