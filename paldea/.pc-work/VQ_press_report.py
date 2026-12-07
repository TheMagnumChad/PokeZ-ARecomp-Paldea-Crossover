"""VQ20: which press produced which move, offline from a finished battle run (no game).

Presses = what the game received: game.log '[input] id 0 buttons <mask> (sampling N)' rising edges, frame = (N - 3) / 2
(up03: ZL at f11000 = sampling 22003). Moves = OCR'd 'X used Y!' lines per capture frame (vh-evidence.json texts,
or frame_text of the captures). Each move line is listed with every face-button press in the 120 frames before the
first capture that shows it.

usage: VQ_press_report.py RUN_DIR   (writes RUN_DIR/vq-presses.json, prints the pairing)
"""
import json
import re
import sys
from pathlib import Path

BITS = {0x1: 'A', 0x2: 'B', 0x4: 'X', 0x8: 'Y', 0x100: 'ZL', 0x200: 'ZR', 0x40: 'L', 0x80: 'R'}


def presses(run):
    out, prev = [], 0
    for m in re.finditer(r'^\[input\] id 0 buttons (0x[0-9a-f]+|0) \(sampling (\d+)', (Path(run) / 'game.log')
                         .read_text('utf-8', errors='replace'), re.M):
        mask, frame = int(m.group(1), 16), (int(m.group(2)) - 3) // 2
        for bit, name in BITS.items():
            if mask & bit and not prev & bit:
                out.append((frame, name))
        prev = mask
    return out


def used_lines(run):
    ev = Path(run) / 'vh-evidence.json'
    if ev.is_file():
        texts = {int(k): v for k, v in json.loads(ev.read_text(encoding='utf-8')).get('texts', {}).items()}
    else:
        from UP_faint import frame_text
        frames = sorted((Path(run) / 'data/build/frames').glob('frame_*.png'))
        texts = dict(zip((int(f.stem.split('_')[1]) for f in frames), frame_text(frames)))
    first = {}
    for f in sorted(texts):
        for ln in re.findall(r'[A-Z][A-Za-z.\' -]{1,20} used [A-Z][A-Za-z\' -]{1,20}!', texts[f]):
            first.setdefault(ln.strip(), f)
    return first


def report(run):
    ps = presses(run)
    rows = []
    for line, f in sorted(used_lines(run).items(), key=lambda x: x[1]):
        near = [f'{p}@f{fr}' for fr, p in ps if f - 120 <= fr <= f and p in 'AXYB']
        rows.append({'first_seen_frame': f, 'line': line, 'presses_in_prev_120': near})
    rep = {'face_presses': [(fr, p) for fr, p in ps if p in ('A', 'B', 'X', 'Y')], 'moves': rows}
    (Path(run) / 'vq-presses.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    return rep


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    r = report(sys.argv[1])
    print(f"{len(r['face_presses'])} face presses received")
    for m in r['moves']:
        print(f"f{m['first_seen_frame']:>6} {m['line']:<40} <- {', '.join(m['presses_in_prev_120']) or '-'}")
