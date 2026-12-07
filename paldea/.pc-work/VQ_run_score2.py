"""VQ105: battle frame rate with the test's own capture stalls and recorder-flagged frames taken out.

  VQ_run_score2.py [--delta D] LABEL [LABEL ...]        (battle window = f12100+D .. f16000+D, as VQ_run_score;
                                                          the court teasers use --delta -6600 -> f5500..f9400)

Why: VQ_run_score's fps=min/median is the [vk] interval fps, and each capture frame stalls the game 245-660 ms
(the PNG save at 2880x1620 lands on frame cap+2: '[slow] frame 2902 420 ms ... render cpu 415 ms'), so every
interval holding a capture was charged the test's own screenshot.
Data the log has (nothing finer exists in these runs):
  [vk] t=T frame F X fps max Mms   one row per ~2 s: frames and wall time per interval, its slowest frame
  [slow] frame F N ms ... [render thread longest: the recorder (present) R ms]   frames over ~50 ms, at most 20
                                                                                 lines a minute (the rest counted)
  [vk] saved build/frames/frame_NNNNN.png                                     the captures
Method (main figure): keep only the [vk] intervals that hold no capture stall (no capture frame c with c..c+5 in
the interval) and no [slow] frame naming the recorder; report median / 5th percentile / min of their fps and their
slowest-frame figures. Subtracting the logged stall ms instead under-corrects: the 20-lines-a-minute [slow] limit
drops many capture stalls (201tv f5800/5860/5920: no [slow] line, interval max 803-814 ms), so that figure
('subtracted') is printed only for comparison.
Not measurable from these logs: a true count of frames over 16.7 / 11.1 ms (frames under ~50 ms are not logged
one by one); slow frames past the 20-a-minute log limit stay in (their count is printed as 'unlogged').
"""
import re
import statistics as st
import sys
from pathlib import Path

QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
VK = re.compile(r'^\[vk\] t=([\d.]+) frame (\d+) ([\d.]+) fps max (\d+)ms')
SLOW = re.compile(r'^\[slow\] frame (\d+) (\d+) ms')
UNLOGGED = re.compile(r'^\[slow\] (\d+) more slow frames')
SAVED = re.compile(r'saved build/frames/frame_(\d+)\.png')
NEAR = 5


def pct(xs, p):
    xs = sorted(xs)
    return xs[max(0, min(len(xs) - 1, round(p / 100 * (len(xs) - 1))))] if xs else float('nan')


def score(label, delta=-6600):
    lo, hi = 12100 + delta, 16000 + delta
    log = (QA / label / 'game.log').read_text(encoding='utf-8', errors='replace').splitlines()
    vk, slow, caps, unlogged, frame = [], [], set(), 0, 0
    for ln in log:
        m = VK.match(ln)
        if m:
            frame = int(m[2])
            vk.append((float(m[1]), frame, float(m[3]), int(m[4])))
            continue
        m = SLOW.match(ln)
        if m:
            slow.append((int(m[1]), int(m[2]), 'the recorder' in ln))
            continue
        m = UNLOGGED.match(ln)
        if m and lo <= frame < hi:
            unlogged += int(m[1])
            continue
        m = SAVED.search(ln)
        if m:
            caps.add(int(m[1]))
    old, new, clean_max = [], [], []
    drop_cap = drop_rec = 0
    for (t0, f0, _, _), (t1, f1, fps, mx) in zip(vk, vk[1:]):
        if not (lo <= f1 < hi) or f1 <= f0 or t1 <= t0:
            continue
        old.append(fps)
        cut = [(f, ms, rec) for f, ms, rec in slow if f0 < f <= f1 and (rec or any(c <= f <= c + NEAR for c in caps))]
        drop_cap += sum(1 for f, _, rec in cut if not rec)
        drop_rec += sum(1 for _, _, rec in cut if rec)
        secs = (t1 - t0) - sum(ms for _, ms, _ in cut) / 1000
        if secs > 0.2:
            new.append((f1 - f0 - len(cut)) / secs)
        if not cut:
            clean_max.append(mx)
    if not old:
        return f'{label}: no [vk] intervals in f{lo}..f{hi}'
    clean = [(fps, mx) for (t0, f0, _, _), (t1, f1, fps, mx) in zip(vk, vk[1:])
             if lo <= f1 < hi and f1 > f0 and not any(f0 < c + k <= f1 for c in caps for k in range(NEAR + 1))
             and not any(f0 < f <= f1 and rec for f, _, rec in slow)]
    cf = [f for f, _ in clean]
    mxs = [m for _, m in clean]
    return (f'{label}: f{lo}-{hi} OLD {min(old):.0f}/{st.median(old):.0f} (min/median) | CLEAN intervals '
            f'{len(clean)}/{len(old)}: median {st.median(cf):.1f} p5 {pct(cf, 5):.1f} min {min(cf):.1f} fps; slowest frame '
            f'per interval median {st.median(mxs):.0f} ms, worst {max(mxs)} ms, intervals with a frame >33 ms '
            f'{sum(m > 33 for m in mxs)}, >50 ms {sum(m > 50 for m in mxs)} | subtracted-method median '
            f'{st.median(new):.1f} (dropped {drop_cap} capture + {drop_rec} recorder frames) | unlogged slow frames {unlogged}')

def cause(ln, f, caps):
    """VQ106: XP's order (temp/xp/note-vq-score-fields.md), first match wins."""
    T = float(re.match(r'^\[slow\] frame \d+ (\d+) ms', ln)[1])
    g = lambda pat: float(m[1]) if (m := re.search(pat, ln)) else 0.0
    R, C, Q, B, G = g(r'render cpu (\d+) ms'), g(r'game cpu (\d+) ms'), g(r'queue wait (\d+) ms'), g(r'pace wait (\d+) ms'), g(r'gpu wait (\d+) ms')
    if any(0 <= f - c <= 3 for c in caps):
        return 'capture'
    rec = re.search(r'the recorder \((?:present|submission)\) (\d+) ms', ln)
    if rec and float(rec[1]) >= 0.5 * (T - 16.7):
        return 'recorder'
    if re.search(r'pipelines? built|programs? compiled|shaders translated', ln):
        return 'compile'
    if B >= 0.6 * T and R <= 2 and C <= 3:
        return 'wait'
    if Q >= 0.6 * T:
        return 'render queue'
    if G >= 0.6 * T:
        return 'gpu'
    return 'other'


def causes(label, delta=-6600):
    lo, hi = 12100 + delta, 16000 + delta
    log = (QA / label / 'game.log').read_text(encoding='utf-8', errors='replace').splitlines()
    caps = {int(m[1]) for ln in log if (m := SAVED.search(ln))}
    n, unl, frame = {}, 0, 0
    for ln in log:
        m = VK.match(ln)
        if m:
            frame = int(m[2])
        m = SLOW.match(ln)
        if m and lo <= int(m[1]) < hi:
            k = cause(ln, int(m[1]), caps)
            n[k] = n.get(k, 0) + 1
        m = UNLOGGED.match(ln)
        if m and lo <= frame < hi:
            unl += int(m[1])
    return f'   slow frames (>~50 ms) by cause in f{lo}-{hi}: ' + ', '.join(f'{k} {v}' for k, v in sorted(n.items())) + f'; unlogged {unl}'


if __name__ == '__main__':
    a = sys.argv[1:]
    d = -6600
    if '--delta' in a:
        i = a.index('--delta')
        d = int(a[i + 1])
        a = a[:i] + a[i + 2:]
    for lab in a:
        try:
            print(score(lab, d))
            print(causes(lab, d))
        except Exception as e:
            print(f'{lab}: ERR {type(e).__name__} {e}')
