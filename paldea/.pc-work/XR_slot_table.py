"""XR: battle-slot audit for W12 ports: per slot the battle graph uses, which SV clip the port placed there (own or
stand-in), whether the slot has the SV clip's events (.traef), and body lean (waist world pitch/roll vs rest) at the
first and last frame and its peak, plus the head's peak roll vs the body. Read-only.
Usage: XR_slot_table.py out.tsv pm1016_00_00 [...]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_headrel as H  # noqa: E402
from za_trinity import Skeleton, Animation  # noqa: E402
S = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data')
SV = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/sv-root/pokemon/data')
SLOTS = [('send-out land', '00155_land02'), ('battle-wait', '00001_battlewait01_loop'),
         ('battle idle (idle_int 3)', '00012_battleidle02'), ('turn to target', '30021_turn_r090'),
         ('Water Gun / special attack', '00450_rangeattack01'), ('Growl / roar', '00300_roar01'),
         ('physical attack', '00400_attack01'), ('hit', '00500_damage01'), ('hit 2', '00501_damage02'),
         ('faint start', '00520_down01_start'), ('faint loop', '00521_down01_loop')]
diff = json.load(open('D:/Games/Paldea/temp/XR-anim-diff.json'))
rows = ['species\tstate\tslot\tclip placed\tSV equivalent\tflag\tbody pitch/roll f0\tlast\tpeak\thead roll peak\tevents']
for g in sys.argv[2:]:
    src = {x.split('<-')[0][:-6]: x.split('<-')[1][:-6] for x in diff[g]['other_sv_clip'] if x.endswith('.tranm')}
    s = Skeleton(str(S / g[:6] / g / (g + '.trskl'))); rest = s.world_matrices()
    for state, slot in SLOTS:
        p = S / g[:6] / g / ('%s_%s.tranm' % (g, slot))
        if not p.is_file():
            continue
        placed = src.get(slot, slot)
        own = (SV / g[:6] / g / ('%s_%s.tranm' % (g, slot))).is_file()
        flag = '' if placed == slot else ('STAND-IN: %s clip in a %s slot' % (placed.split('_', 1)[1], state))
        a = Animation(str(p)); n = max(a.frames - 1, 0)
        def body(k):
            (_, _, _), (y, pi, r) = H.rel(s, H.world(s, a, k), rest)
            return pi, r
        f0, fl = body(0), body(n)
        pk = max((body(k) for k in range(0, n + 1, max(1, n // 20))), key=lambda t: abs(t[0]) + abs(t[1]))
        hr = max(abs(H.rel(s, H.world(s, a, k), rest)[0][2]) for k in range(0, n + 1, max(1, n // 20)))
        ev = (S / g[:6] / g / ('%s_%s.traef' % (g, slot))).is_file()
        rows.append('\t'.join(map(str, [g, state, slot, placed, slot if own else '(none in SV)', flag, f0, fl, pk, hr,
                                        'yes' if ev else 'no'])))
Path(sys.argv[1]).write_text('\n'.join(rows) + '\n')
print('\n'.join(r for r in rows if 'STAND-IN' in r or r.startswith('species')))
