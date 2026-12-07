"""XU: spec vhn-89xs5 = vhn-88xu3 + xu-nemona-slots-01 (Lida event files clamped to her clips: btl01_idle01 221->181,
lose01_start 151->121). Usage: XU_spec_slots.py (refuses an existing label; then VY_preflight.py)"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from LEAD_clone_vh import VH, clone  # noqa: E402

DST = '89xs5'
CAPS = list(range(12300, 12460, 30)) + list(range(14600, 15800, 100))
PURPOSE = ('XU vhn-89xs5: vhn-88xu3 + xu-nemona-slots-01 (her battle-idle and lose-start event files end at her own '
           'clip ends instead of Lida\'s: no-blink/motion-lock spans 221->181 and 151->121; nothing else). Captures: '
           'challenge/advent f12300-f12450 every 30 (control: her advent event files already match, so identical to '
           '88xu3) and the lose stretch f14600-f15700 every 100 (Quaxly faints -> her lose close-up). Compare with '
           '88xu3: if event spans drive the slot length, 88xu3 holds her last lose-start pose ~30 f (0.5 s) before the '
           'lose loop and holds the battle-idle end pose ~40 f each idle cycle; 89xs5 goes straight on. If the frames '
           'match 88xu3 exactly, the overruns are cosmetic (blink/foley) only.')

if __name__ == '__main__':
    if (VH / f'vhn-{DST}-spec.json').exists():
        raise SystemExit(f'vhn-{DST} exists; refusing')
    out = clone('88xu3', DST, PURPOSE, add=['xu-nemona-slots-01/xu-nemona-slots-01.json'])
    s = json.loads(Path(out).read_text())
    pp = Path(s['command'][-1])
    plan = json.loads(pp.read_text())
    assert len(CAPS) == 18 and plan['stop_frame'] >= CAPS[-1], (len(CAPS), plan['stop_frame'])
    plan['capture_frames'] = CAPS
    pp.write_text(json.dumps(plan))
    print(out, CAPS)
