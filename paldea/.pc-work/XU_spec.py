"""XU: spec vhn-86xu1 = vhn-84c + private/xu-nemona-throw-01 (mounted last), f12730 capture swapped for f16400.
Usage: XU_spec.py   (refuses an existing label; then run VY_preflight.py on the printed spec)"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from LEAD_clone_vh import VH, clone  # noqa: E402

DST = '86xu1'
PURPOSE = ('XU vhn-86xu1: vhn-84c + xu-nemona-throw-01 (Nemona ballthrow01 .tranm re-retimed from SV f44, after her '
           'small toss, release f18 on the host send-out frame; .tracm retimed to the same 81 frames, was 141). '
           'Right when: f12400 no overhead-arm toss pose; she is at or just past her big-throw release (arm '
           'forward/down, weight on front leg) with the ball in flight ahead of her; f12430 Quaxly appearing while '
           'she is in follow-through (back leg kicked up) or recovering; f12460 recovering to battle stance; '
           'f12490/f12520 battle idle, no second throw at any point. Player send-out f12550-f12610 unchanged. '
           'f16400/f16900: stance baseline, this layer does not touch it (feet still tiptoe = expected here).')

if __name__ == '__main__':
    if (VH / f'vhn-{DST}-spec.json').exists():
        raise SystemExit(f'vhn-{DST} exists; refusing')
    out = clone('84c', DST, PURPOSE, add=['xu-nemona-throw-01/xu-nemona-throw-01.json'])
    s = json.loads(Path(out).read_text())
    plan_path = Path(s['command'][-1])
    plan = json.loads(plan_path.read_text())
    caps = plan['capture_frames']
    assert 16400 not in caps and 12730 in caps, caps
    plan['capture_frames'] = sorted([c for c in caps if c != 12730] + [16400])
    plan_path.write_text(json.dumps(plan))
    print(out, plan['capture_frames'])
