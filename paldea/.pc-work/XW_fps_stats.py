"""XW: frame-rate cost split from QA game.log files (read-only).
Usage: python XW_fps_stats.py RUN_DIR [RUN_DIR...]   (dirs holding game.log)
Per run: '[vk] t=' interval lines (fps, draws/frame, gpu wait ms/s) and '[slow] frame' lines
(median of each cost part over slow frames that built no pipelines/shaders = steady slow frames).
"""
import re, statistics as st, sys
from pathlib import Path

VK = re.compile(r'\[vk\] t=([\d.]+) frame (\d+) ([\d.]+) fps max (\d+)ms level (\S+) \((\d+) draws.*?(\d+) passes.*?wait (\d+)ms')
SLOW = re.compile(r'\[slow\] frame \d+ (\d+) ms in ([^:]*):(.*)')
PARTS = ('gpu wait', 'render cpu', 'game cpu', 'queue wait', 'vsync/pace wait')


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else 0


def run(d):
    vk, slow = [], []
    for line in open(Path(d) / 'game.log', encoding='utf-8', errors='replace'):
        m = VK.search(line)
        if m:
            t, fr, fps, mx, lv, draws, passes, wait = m.groups()
            vk.append((float(t), float(fps), int(mx), int(draws), int(passes), int(wait)))
            continue
        m = SLOW.search(line)
        if m and 'pipeline' not in m.group(3) and 'shader' not in m.group(3) and 'upload' not in m.group(3):
            parts = {k: int(v) for k, v in re.findall(r'(gpu wait|render cpu|game cpu|queue wait|vsync/pace wait) (\d+) ms', m.group(3))}
            slow.append((int(m.group(1)), parts))
    live = [v for v in vk[3:]]  # (the first intervals are boot)
    if not live:
        return f'{Path(d).name}: no fps lines'
    fps = [v[1] for v in live]
    sixty = sum(f >= 59.5 for f in fps) / len(fps)
    # per frame: draws and gpu wait over the interval / frames in it
    dpf = [v[3] / max(1, v[1] * 2) for v in live]  # (interval default 2 s)
    wpf = [v[5] / max(1, v[1] * 2) for v in live]
    out = [f'{Path(d).name}: {len(live)} intervals, fps median {st.median(fps):.1f} p10 {q(fps, .1):.1f} min {min(fps):.1f}, '
           f'>=59.5 fps {sixty:.0%}; draws/frame median {st.median(dpf):.0f} max {max(dpf):.0f}; gpu wait/frame median {st.median(wpf):.2f} ms max {max(wpf):.1f} ms']
    if slow:
        med = {k: st.median([p.get(k, 0) for _, p in slow]) for k in PARTS}
        out.append(f'  steady slow frames {len(slow)}: gap median {st.median([g for g, _ in slow])} ms; ' +
                   ', '.join(f'{k} {v:.0f}' for k, v in med.items()))
    return '\n'.join(out)


if __name__ == '__main__':
    assert q([1, 2, 3, 4], .5) == 3 and q([], .5) == 0
    for d in sys.argv[1:]:
        print(run(d))
