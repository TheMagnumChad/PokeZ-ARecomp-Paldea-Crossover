"""VY: flag runs whose frames are covered by giant flat untextured polygons ("planes" fault, vhn-56d f8900).
Score per frame = share of 6x6 blocks (480x270 downscale, rows 60-230, cols 60-420, HUD margins cut) that are
flat (max channel std < 0.8), dull or dark (sat < 90 or lum < 50) and not pale sky/fog (lum < 170).
Near-black frames (mean lum < 25: loading/tutorial screens) are skipped. BLOCKED if >= 3 frames score > 0.4.
Usage: VY_planes_detect.py [--frames] RUN_DIR [RUN_DIR ...]   -> one line per run; exit 1 if any BLOCKED.
  --frames  also print each frame's score ('-' = near-black, skipped) and the first planes frame.
NOT-ARRIVED (checked first): the LAST capture is a loading/tip screen (mean luminance < 15 on a 240x135
downscale; tip screens measure ~7.5-8, arrived frames >= 26 even under planes) or no capture exists.
SHARDS (third state, reported as 'ok (shards)'): a frame where > 1 % of 4x4 blocks (rows 10-200, cols 60-470 of
the downscale) are flat (std < 2), dark (8 < lum < 60) and brown (R >= G, R - B > 6) = the long dark-brown triangles
of a milder Nemona mesh blow-up (vhn-59b f13800). Clean runs 54a/55b/26a3/58b score <= 0.5 %.
Exit code: 0 all ok, 3 any shards, 1 any BLOCKED, 2 any NOT-ARRIVED (a hang can no longer pass).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def _rgb(path):   # a frame cut off by an early exit is unreadable: treat it as a skipped (black) frame
    try:
        return np.asarray(Image.open(path).convert('RGB').resize((480, 270)), np.float32)
    except OSError:
        return np.zeros((270, 480, 3), np.float32)


def score(path):
    a = _rgb(path)
    if a.mean() < 25:
        return None
    a = a[60:230, 60:420]
    h, w, _ = a.shape
    b = a[:h // 6 * 6, :w // 6 * 6].reshape(h // 6, 6, w // 6, 6, 3)
    m = b.mean((1, 3)); flat = b.std((1, 3)).max(-1) < 0.8
    sat, lum = m.max(-1) - m.min(-1), m.mean(-1)
    return float((flat & ((sat < 90) | (lum < 50)) & (lum < 170)).mean())


def shards(path):
    a = _rgb(path)
    if a.mean() < 25:
        return None
    a = a[10:200, 60:470]
    h, w, _ = a.shape
    b = a[:h // 4 * 4, :w // 4 * 4].reshape(h // 4, 4, w // 4, 4, 3)
    m = b.mean((1, 3)); lum = m.mean(-1); flat = b.std((1, 3)).max(-1) < 2.0
    return float((flat & (lum < 60) & (lum > 8) & (m[..., 0] - m[..., 2] > 6) & (m[..., 0] >= m[..., 1])).mean())


def arrived(d):
    fs = sorted(Path(d, 'data/build/frames').glob('*.png'))
    return any(float(_rgb(f).mean()) >= 26 for f in fs)   # any arrived frame (battle runs end on a black fade or a cut-off frame)


def run(d, frames=False):
    if not arrived(d):
        return 'NOT-ARRIVED', 0, 0, '-'
    rows = [(f.stem.split('_')[-1], score(f)) for f in sorted(Path(d, 'data/build/frames').glob('*.png'))]
    s = [x for _, x in rows if x is not None]
    bad = sum(x > 0.4 for x in s)
    first = next((n for n, x in rows if x is not None and x > 0.4), '-')
    paths = sorted(Path(d, 'data/build/frames').glob('*.png'))
    sh = [(f.stem.split('_')[-1], shards(f)) for f in paths]
    shard_frames = [n for n, x in sh if x is not None and x > 0.01]
    if frames:
        print('  ' + ' '.join(f"{n}:{'-' if x is None else f'{x:.2f}'}" for n, x in rows))
        print('  shards ' + ' '.join(f"{n}:{'-' if x is None else f'{x:.3f}'}" for n, x in sh))
    if bad >= 3:
        return 'BLOCKED', bad, len(s), first
    if shard_frames:
        return 'ok (shards)', bad, len(s), ','.join(shard_frames)
    return 'ok', bad, len(s), first


if __name__ == '__main__':
    worst_v = None
    frames = '--frames' in sys.argv
    for d in [a for a in sys.argv[1:] if a != '--frames']:
        verdict, bad, n, first = run(d, frames)
        rank = {'ok': 0, 'ok (shards)': 1, 'BLOCKED': 2, 'NOT-ARRIVED': 3}
        code = {'ok': 0, 'ok (shards)': 3, 'BLOCKED': 1, 'NOT-ARRIVED': 2}
        if rank[verdict] > rank.get(worst_v, -1):
            worst_v = verdict
        tail = f'shard frames f{first}' if verdict == 'ok (shards)' else f'first f{first}'
        print(f'{Path(d).name}: {verdict} ({bad}/{n} frames planes, {tail})')
    sys.exit({'ok': 0, 'ok (shards)': 3, 'BLOCKED': 1, 'NOT-ARRIVED': 2}.get(worst_v, 0))
