"""XS battle-input twins of the r01t timing twins (r01t queued, XS_bases_rel_t.py unchanged): the battle input copies the
only on-disk scripted trainer win, vhn-201tar1 (vq-save-result.json: PLD_EK_NEMONA_WON 1, won true; plan
D:/Games/Paldea/temp/vh/snap-408cfb39c3/vhn-201tar1.json; VH_nemona.py TEASER5/6 lines 1831-1836). Z-A battles are
real-time: A only clears the challenge / send-out text; a move needs ZL held (lock-on, move diamond) and the move's face
button. The diamond puts move slot 1 on X (VH_nemona.py: "slot 1 Leafage on X, Tail Whip on A"). Seed lead = slot 0
Diancie (the seed's own hover occupant, so it acts: party-slot rule), slot-1 move = Diamond Storm (591).
Shape (201tar1): A every 120 f until the fight, then ZL:720 every 750 f with X every 60 f from +50 inside each hold.
Here: talk as r01 (A every 60, f9300-10000), A every 120 f10100-10700, ZL/X cycles f10750-17100.

    python -B XS_bases_rel_u.py spec | dry [--keep] | check <plan> | run <plan>
"""
import json
import sys
from pathlib import Path

import XS_bases_rel_t as RT

R = RT.R
LABELS = {'schedar': 'xs-schedar-r01u', 'navi': 'xs-navi-r01u'}
_plan, _see = RT.plan, RT.see


def battle_input(start=10100, text_end=10700, end=17100):
    keys = [f'{f}:A:8' for f in range(start, text_end + 1, 120)]
    for s0 in range(text_end + 50, end, 750):
        keys.append(f'{s0}:ZL:720')
        keys += [f'{t}:X:10' for t in range(s0 + 50, min(s0 + 720, end), 60)]
    return keys


def plan(base):
    p, rec = _plan(base)
    keep = [e for e in p['input'].split(',') if int(e.split(':')[0]) < 10100]
    p.update(label=LABELS[base], input=','.join(keep + battle_input()))
    return p, rec


def see(base, rec):
    return (_see(base, rec).replace(RT.LABELS[base], LABELS[base])
            .replace('battle only, A every 90 f from f10100 to f17100',
                     'battle only; input shaped as vhn-201tar1: A every 120 f to f10700, then ZL held 720 f every 750 f '
                     'with X (move slot 1, Diamond Storm) every 60 f to f17100'))


R.plan, R.see, R.LABELS = plan, see, LABELS

if __name__ == '__main__':
    if sys.argv[1] == 'spec':                        # R.main writes R's own path as the command: point it here
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            R.main()
        for line in buf.getvalue().splitlines():
            d = json.loads(Path(line).read_text(encoding='utf-8'))
            d['command'][2] = Path(__file__).as_posix()
            Path(line).write_text(json.dumps(d, indent=1), encoding='utf-8')
            print(line)
    else:
        R.main()
