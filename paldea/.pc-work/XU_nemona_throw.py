"""XU: Nemona's send-out = her SV big throw only (no small toss first), release on Z-A's send-out frame.

Live pack (ek5 store, from W24 v3 chars3g-pg-02): tr4003_00_01020_ballthrow01 = .tranm retimed by W24_secondary.retime
(81 f, SV f34..140, release f18) + SV's own .tracm (blend-shape face curves, 141 f, NOT retimed) + host Lida .traef.
Two defects:
  1. retime() trims the lead-in only to 'wind-up <= 2x', so clip f0..~8 is the tail of SV's small toss (SV f20-38:
     hand overhead, ball tossed up).
  2. the slot's .tracm still says 141 frames while the body clip says 81. Native frames show her body running at
     ~0.5-0.6x (toss / wind-up / follow-through 30 game frames apart at 60 fps), so Quaxly (released on Z-A's fixed
     send-out point) is out before her throw. Inferred: the engine sizes the slot from the longer component.
Fix: start the retime at the hand-height trough between SV's toss and the big throw, release still lands on the host's
release frame; retime the .tracm with the same time map so both components are 81 frames.

    XU_nemona_throw.py build   -> private/xu-nemona-throw-01 (romfs/ + xu-nemona-throw-01.json); refuses to overwrite
    XU_nemona_throw.py --check -> rebuild in memory, run the self-checks, write nothing
"""
import hashlib, json, struct, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W24_secondary as S  # noqa: E402
import W24_tranm as T  # noqa: E402
import RP_svface as R  # noqa: E402  (tracm codec; also registers the schema in TRACS_io)

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
NAME = 'xu-nemona-throw-01'
STORE = Path('D:/Games/Paldea/shared-build/store/ek5@c87b927395/romfs')
SV = PRIV / 'w24/sv-root/chara/motion_uq/tr0040_friend/tr0040_00_01320_ballthrow01.tranm'
ZA = PRIV / 'w24/za-root/ik_chara'
HOST_SKL = ZA / 'model_uq/tr0007_00_friend_f/tr0007_00.trskl'
HOST_THROW = ZA / 'motion_uq/tr0007_00_friend_f/tr0007_00_01020_ballthrow01.tranm'
MOT = 'ik_chara/motion_uq/tr4003_00_friendxx'
SKL = STORE / 'ik_chara/model_uq/tr4003_00_friendxx/tr4003_00.trskl'
TRANM = f'{MOT}/tr4003_00_01020_ballthrow01.tranm'
TRACM = f'{MOT}/tr4003_00_01020_ballthrow01.tracm'
LIVE_TRACM_SHA = 'aa546c9b598e'          # = SV tr0040_00_01320_ballthrow01.tracm, byte for byte


def hand_y(rig, raw):
    a = S._anim(raw)
    n = int(a.frames)
    lt, lq = T.evaluate(rig, a, n)
    wt, _ = rig.world(lt, lq)
    return (wt[:, rig.index['right_hand']] - wt[:, rig.index['waist']])[:, 1]


def post_toss_start(rig, raw, rel):
    """SV frame where the toss is over: the lowest hand between the toss peak and the throw's wind-up."""
    y = hand_y(rig, raw)
    toss = int(np.argmax(y[:rel - 25]))                 # small toss peak (SV f30-35); wind-up peak is f65-70
    return toss + int(np.argmin(y[toss:rel - 15])), toss


def retime_tracm(raw, knots_out, knots_in, n_out):
    root = R.tracm_load(raw)
    for info in [root.f[0]] + [e.f[6].f[0] for e in root.f.get(1, []) if 6 in e.f]:
        info.f[1] = n_out
    src = np.interp(np.arange(n_out, dtype=np.float64), knots_out, knots_in)
    for ch in R.blend_channels(root):
        kind, trk = ch.f.get(2), ch.f.get(3)
        if kind == 2:                                    # per-frame f32
            cnt, b = trk.f[0]
            v = np.frombuffer(b, '<f4')
            trk.f[0] = (n_out, np.interp(src, np.arange(cnt), v).astype('<f4').tobytes())
        elif kind == 4:                                  # keyed: u8 frames + f32 values -> one key per output frame
            (nk, fb), (_, vb) = trk.f[0], trk.f[1]
            fr = np.frombuffer(fb, 'u1').astype(np.float64)
            v = np.frombuffer(vb, '<f4')
            keep = np.r_[True, np.diff(fr) > 0]          # SV ends with a duplicate last key; interp needs unique x
            out = np.interp(src, fr[keep], v[keep]).astype('<f4')
            frames = list(range(n_out)) + ([n_out - 1] if nk > 1 and fr[-1] == fr[-2] else [])
            out = np.r_[out, out[-1:]] if len(frames) > n_out else out
            trk.f[0] = (len(frames), bytes(frames))
            trk.f[1] = (len(frames), out.astype('<f4').tobytes())
        elif kind not in (1, None):
            raise ValueError(f'tracm track kind {kind} not handled ({ch.f.get(0)})')
    return R.TI.dump(root)


def build_files():
    rig = S.rig_of(SKL.read_bytes())
    host_rig = S.rig_of(HOST_SKL.read_bytes())
    host_n, _, _, host_rel, _ = S.release_frame(host_rig, HOST_THROW.read_bytes())
    sv = SV.read_bytes()
    n, _, _, rel, _ = S.release_frame(rig, sv)
    start, toss = post_toss_start(rig, sv, rel)
    S.MAX_SPEEDUP = (rel - start) / host_rel            # retime() starts at rel - MAX_SPEEDUP * host_rel = start
    tranm, rep = S.retime(rig, sv, host_n, host_rel)
    tracm_raw = (STORE / TRACM).read_bytes()
    assert hashlib.sha256(tracm_raw).hexdigest().startswith(LIVE_TRACM_SHA), 'live .tracm changed; re-check'
    tracm = retime_tracm(tracm_raw, [0.0, float(host_rel), float(host_n - 1)],
                         [float(start), float(rel), float(n - 1)], host_n)
    rep.update(sv_toss_peak=toss, host_frames=host_n, host_release=host_rel)
    check(rig, tranm, tracm, rep)
    return {TRANM: tranm, TRACM: tracm}, rep


def check(rig, tranm, tracm, rep):
    a = S._anim(tranm)
    assert int(a.frames) == rep['host_frames'], a.frames
    assert abs(rep['result_release'] - rep['host_release']) <= 2, rep
    y = hand_y(rig, tranm)
    # no toss: from f0 the hand only rises into the wind-up (no overhead hand, then dip, before the release)
    assert y[0] < 0.25 and y[0] <= y[:rep['host_release']].min() + 0.03, (y[0], y[:rep['host_release']].min())
    root = R.tracm_load(tracm)                          # codec round-trip
    assert root.f[0].f[1] == rep['host_frames']
    for ch in R.blend_channels(root):
        if ch.f.get(2) == 4:
            nk, fb = ch.f[3].f[0]
            assert nk == len(fb) and max(fb) == rep['host_frames'] - 1


def manifest(files):
    return {'source': 'XU_nemona_throw.py (SV tr0040_00_01320_ballthrow01 + live ek5 .tracm)',
            'files': {k: {'bytes': len(v), 'sha256': hashlib.sha256(v).hexdigest()} for k, v in sorted(files.items())}}


if __name__ == '__main__':
    files, rep = build_files()
    print(json.dumps(rep))
    if sys.argv[1:] == ['build']:
        out = PRIV / NAME
        if out.exists():
            raise SystemExit(f'{out} exists; refusing to overwrite')
        for k, v in files.items():
            p = out / 'romfs' / k
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(v)
        (out / f'{NAME}.json').write_text(json.dumps(manifest(files), indent=1))
        print(out.as_posix())
    elif sys.argv[1:] != ['--check']:
        raise SystemExit(__doc__)
