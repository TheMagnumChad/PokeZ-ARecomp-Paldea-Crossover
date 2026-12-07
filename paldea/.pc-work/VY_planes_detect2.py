"""VY: planes detector v2 (VY_planes_detect.py v1 is kept unchanged).

Why v1 missed planes: it scored only rows 60-230 / cols 60-420 of a 480x270 downscale and only blocks that were nearly
perfectly flat (std < 0.8) AND dull or dark, so a lit, SATURATED sheet in the upper right (vhn-77a f13600, orange) scored
0, and v1 also called vhn-59e clean although f13000/f14400/... are covered (checked by eye: orange planes over the top
half). v2 scores the colours of the exploded skinned characters themselves: smooth (6x6 block std < 1.5) areas that are
salmon/orange (R > 140, R - B > 55, R >= G) or near-black (mean < 38), over the whole frame except the bottom HUD band
and the left icon strip. Calibration (max per run): clean 54a .025, 26a3 .016, 75a .014, 67u .021, 59e2 .006, 34d .010;
blocked 77a .861, 72a .511, 72a2 .820, 36e .584, 59b .614, 59e .610. Plane frame: score > 0.05. BLOCKED: >= 2 plane
frames; 1 frame = 'ok (planes 1 frame)' (exit 3, review it). NOT-ARRIVED as v1 (exit 2).
Usage: VY_planes_detect2.py [--frames] RUN_DIR ...
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import VY_planes_detect as V1

FRAME_T, BLOCK_N = 0.05, 2


def score(path):
    a = np.asarray(Image.open(path).convert('RGB').resize((480, 270)), np.float32)
    if a.mean() < 25:
        return None
    a = a[0:228, 40:470]
    h, w, _ = a.shape
    b = a[:h // 6 * 6, :w // 6 * 6].reshape(h // 6, 6, w // 6, 6, 3)
    m = b.mean((1, 3)); smooth = b.std((1, 3)).max(-1) < 1.5
    r, g, bl = m[..., 0], m[..., 1], m[..., 2]
    orange = (r > 140) & (r - bl > 55) & (r >= g)
    dark = m.mean(-1) < 38
    return float((smooth & (orange | dark)).mean())


def run(d, frames=False):
    if not V1.arrived(d):
        return 'NOT-ARRIVED', []
    rows = [(f.stem.split('_')[-1], score(f)) for f in sorted(Path(d, 'data/build/frames').glob('*.png'))]
    hits = [n for n, x in rows if x is not None and x > FRAME_T]
    if frames:
        print('  ' + ' '.join(f"{n}:{'-' if x is None else f'{x:.2f}'}" for n, x in rows))
    return ('BLOCKED' if len(hits) >= BLOCK_N else 'ok (planes 1 frame)' if hits else 'ok'), hits


if __name__ == '__main__':
    code = {'ok': 0, 'ok (planes 1 frame)': 3, 'BLOCKED': 1, 'NOT-ARRIVED': 2}
    worst = 0
    frames = '--frames' in sys.argv
    for d in [a for a in sys.argv[1:] if a != '--frames']:
        v, hits = run(d, frames)
        worst = max(worst, code[v]) if code[v] != 3 or worst < 1 else worst
        print(f'{Path(d).name}: {v} ({len(hits)} plane frames{": f" + ",".join(hits) if hits else ""})')
    sys.exit(worst)
