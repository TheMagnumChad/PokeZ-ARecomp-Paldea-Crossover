"""XU: spec vhn-88xu2 = vhn-86xu1 with xu-nemona-throw-01 swapped for xu-nemona-throw-02; dense throw captures.
Usage: XU_spec2.py   (refuses an existing label; then VY_preflight.py on the printed spec)"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from LEAD_clone_vh import VH, clone  # noqa: E402

DST = '88xu2'
CAPS = list(range(12482, 12555, 6)) + [12566, 12578, 12590, 16400, 16900]
PURPOSE = ('XU vhn-88xu2: vhn-86xu1 with throw-02 (SV release pose f70 on clip f55, where 86xu1 showed the game lets '
           'go; 126 f at 1x, SV f15->f40 crossfade instead of the toss; face file same map). Captures every 6 f '
           'f12482-f12554, then f12566/12578/12590, f16400/f16900. Right when: wind-up (knee up, ball hand back) '
           'through ~f12500; the ball leaves her hand while the arm whips forward over/in front of her head (~f12510, '
           '+-8); f12520-f12540 follow-through with the ball flying forward onto the court; sparkle on the court in '
           'front of her; Quaxly standing in the wide shot foreground within ~30 f of the sparkle (by ~f12578). '
           'Read the frame where the ball is first free of the hand and her pose there: that pose\'s clip frame is '
           'the measured detach frame for the final retime. f16400/f16900: stance baseline (no stance layer here).')

if __name__ == '__main__':
    if (VH / f'vhn-{DST}-spec.json').exists():
        raise SystemExit(f'vhn-{DST} exists; refusing')
    out = clone('86xu1', DST, PURPOSE, drop=['xu-nemona-throw-01'], add=['xu-nemona-throw-02/xu-nemona-throw-02.json'])
    s = json.loads(Path(out).read_text())
    plan_path = Path(s['command'][-1])
    plan = json.loads(plan_path.read_text())
    assert len(CAPS) == 18 and plan['stop_frame'] >= CAPS[-1]
    plan['capture_frames'] = CAPS
    plan_path.write_text(json.dumps(plan))
    print(out, CAPS)
