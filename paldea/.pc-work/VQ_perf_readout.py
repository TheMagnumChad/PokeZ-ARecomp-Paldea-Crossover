"""VQ72: per-run timing readout from a QA run's game.log (offline; the same parsing VH_nemona's frozen readout uses).

  LARECOMP_LOG_PACE lines (nvn/pace.c)  -> vh-pace-lines.txt (frame-tagged) + vh-pace-summary.json
  LARECOMP_VK_PROF fps-line suffixes     -> vh-vkprof-lines.txt; '[gpuprof]' rows -> vh-gpuprof-lines.txt;
                                            vh-prof-summary.json (per-frame render-thread split, gpu/cpu-wait/present
                                            parts; GPU ms by row kind over the slow frames)
Frames: a pace line has no frame number: frame = last '[vk] t=.. frame N' / '[slow] frame N' anchor + pace lines since.
usage: VQ_perf_readout.py RUN_DIR [F0 F1]   (default window 9000 16900)
"""
import json
import re
import sys
from pathlib import Path

NUM = r'(-?[0-9.]+)'
ANCHOR = re.compile(r'^\[(?:vk\] t=[0-9.]+|slow\]) frame ([0-9]+) ')
PACE = re.compile(r'\[pace\] period ([0-9.]+) blocked ([0-9.]+) busy ([0-9.]+) cost [0-9.]+ ms \(queue wait [0-9.]+, cpu '
                  r'([0-9.]+), render cpu ([0-9.]+), gpu -?[0-9.]+, gpu wait ([0-9.]+)')
TOTALS = {'gpu': r' \| gpu ' + NUM, 'cpu_exec': r' cpu exec ' + NUM, 'draw': r' draw ' + NUM + r' \(pre', 'pre': r'\(pre ' + NUM,
          'key': r' key ' + NUM, 'dyn': r' dyn ' + NUM, 'sets': r' sets ' + NUM + r' tex', 'tex': r' tex ' + NUM + r' \(upload',
          'tex_upload': r'\(upload ' + NUM, 'vtx': r'\) vtx ' + NUM, 'submit': r'\) submit ' + NUM + ' ms'}
PER_FRAME = {'gpu_frame_game': r'gpu/frame game ' + NUM, 'gpu_frame_span': r' span ' + NUM,
             'cpu_wait_slot': r'cpu wait/frame slot ' + NUM, 'cpu_wait_acquire': r'cpu wait/frame slot [0-9.]+ acquire ' + NUM,
             'cpu_wait_present': r'acquire [0-9.]+ present ' + NUM, 'present_submit': r'present/frame submit ' + NUM,
             'present_acquire': r'present/frame submit [0-9.]+ acquire ' + NUM, 'present_blit': r' blit ' + NUM,
             'present_end': r' end ' + NUM}


def _stat(xs, p95=True):
    xs = sorted(xs)
    out = {'min': xs[0], 'median': xs[len(xs) // 2]}
    if p95:
        out['p95'] = xs[min(len(xs) - 1, int(0.95 * len(xs)))]
    return {k: round(v, 3) for k, v in out.items()}


def pace(run, f0=9000, f1=16900):
    text = (Path(run) / 'game.log').read_text(encoding='utf-8', errors='replace').splitlines()
    frame, tagged, rows = None, [], []
    for ln in text:
        m = ANCHOR.search(ln)
        if m:
            frame = int(m[1])
            continue
        m = PACE.search(ln)
        if m:
            frame = frame + 1 if frame is not None else None
            tagged.append(f'{frame if frame is not None else "?"} {ln}')
            if frame is not None and f0 <= frame <= f1 and '(no gameplay)' not in ln:
                rows.append(tuple(float(x) for x in m.groups()))
    if not tagged:
        return None
    (Path(run) / 'vh-pace-lines.txt').write_text(''.join(x + '\n' for x in tagged[:200000]), encoding='utf-8')
    names = ('period', 'pacing_sleep_blocked', 'busy', 'game_cpu', 'render_cpu', 'gpu_wait')
    summ = {'window': [f0, f1], 'pace_lines': len(tagged), 'frames_gameplay': len(rows),
            **({n: _stat([r[i] for r in rows]) for i, n in enumerate(names)} if rows else {}),
            'busy_under_11.1ms_pct': round(100 * sum(r[2] < 11.1 for r in rows) / len(rows), 1) if rows else None}
    (Path(run) / 'vh-pace-summary.json').write_text(json.dumps(summ, indent=1), encoding='utf-8')
    return summ


def prof(run, f0=9000, f1=16900):
    text = (Path(run) / 'game.log').read_text(encoding='utf-8', errors='replace').splitlines()
    vk = [ln for ln in text if ln.startswith('[vk] t=') and ' | gpu ' in ln]
    gp = [ln for ln in text if ln.startswith('[gpuprof]')]
    if not vk and not gp:
        return None
    (Path(run) / 'vh-vkprof-lines.txt').write_text(''.join(x + '\n' for x in vk), encoding='utf-8')
    (Path(run) / 'vh-gpuprof-lines.txt').write_text(''.join(x + '\n' for x in gp[:50000]), encoding='utf-8')
    vals, prev_t = {}, None
    for ln in vk:
        m = re.match(r'^\[vk\] t=([0-9.]+) frame ([0-9]+) ([0-9.]+) fps', ln)
        t, fr, fps = float(m[1]), int(m[2]), float(m[3])
        nfr = max(fps * (t - prev_t), 1.0) if prev_t else None
        prev_t = t
        if not f0 <= fr <= f1:
            continue
        for k, rx in TOTALS.items():
            mm = re.search(rx, ln)
            if mm and nfr:
                vals.setdefault(k, []).append(float(mm[1]) / nfr)
        for k, rx in PER_FRAME.items():
            mm = re.search(rx, ln)
            if mm:
                vals.setdefault(k, []).append(float(mm[1]))
    kinds, slow_frames = {}, 0
    for ln in gp:
        if 'slow frame: GPU' in ln:
            slow_frames += 1
            continue
        mm = re.match(r'^\[gpuprof\]\s+([0-9.]+) ms\s+[0-9.]+%\s+(.*)$', ln)
        if not mm:
            continue
        row, c = mm[2], re.search(r'cs ([0-9a-f]+)', mm[2])
        if row.startswith('dispatch') and c:
            kind = 'compute cs ' + c[1]
        elif 'color 0x0' in row and 'depth yes' in row:
            kind = 'depth-only pass'
        elif row.startswith('pass:'):
            wh = re.search(r'color ([0-9]+x[0-9]+)', row)
            kind = f"color pass {wh[1] if wh else '?'} depth {'yes' if 'depth yes' in row else 'no'}"
        else:
            kind = row.split(' ')[0]
        k = kinds.setdefault(kind, [0.0, 0])
        k[0] += float(mm[1])
        k[1] += 1
    summ = {'window': [f0, f1], 'vkprof_lines': len(vk),
            'render_thread_ms_per_frame': {k: _stat(v) for k, v in vals.items()},
            'gpuprof_slow_frames': slow_frames,
            'gpuprof_ms_by_kind': {k: {'total_ms': round(v[0], 1), 'rows': v[1]}
                                   for k, v in sorted(kinds.items(), key=lambda kv: -kv[1][0])[:15]}}
    (Path(run) / 'vh-prof-summary.json').write_text(json.dumps(summ, indent=1), encoding='utf-8')
    return summ


if __name__ == '__main__':
    run = sys.argv[1]
    f0, f1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (9000, 16900)
    print(json.dumps({'pace': pace(run, f0, f1), 'prof': prof(run, f0, f1)}, indent=1))
