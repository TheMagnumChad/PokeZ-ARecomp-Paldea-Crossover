"""XA v3 batch (XA_room_nav3: v2 grid with flat runs merged into large convex faces; outputs -03): build every real-entrance room's navmesh (XA_room_nav) in one static slot job; player house p1_ekhm first.
Rooms = imported_port_room column of D:/Games/Paldea/temp/xb/sv-real-entrances-xb9.tsv; collider romfs = the staged
room layer found for it (D:/Games/Paldea/temp/xa/room-colliders.txt; KN kn-03/<room> or the shared store).
Resumable: a room whose stage exists is skipped. Usage: XA_room_nav_batch.py <run>/vp-shared.json"""
import subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
rows = [l.split() for l in Path('D:/Games/Paldea/temp/xa/room-colliders.txt').read_text().splitlines() if l.strip()]
rows = sorted(rows, key=lambda r: r[0] != 'p1_ekhm')
if 'p1_ekhm' not in [r[0] for r in rows]:
    rows.insert(0, ['p1_ekhm', 'store'])
fails = []
for area, *src in rows:
    if (PRIV / f'xa-roomnav-{area}-03').exists():
        continue
    cmd = [sys.executable, '-B', str(HERE / 'XA_room_nav3.py'), 'build', '--area', area, '--pin', sys.argv[1], '--out', str(PRIV / f'xa-roomnav-{area}-03')]
    if src and src[0] not in ('store', 'NONE') and '/shared-build/' not in src[0]:
        cmd += ['--extra', src[0].rsplit('/field_graphic/', 1)[0]]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(area, 'ok' if r.returncode == 0 else 'FAIL', (r.stdout.strip().splitlines() or [''])[0][:160], flush=True)
    if r.returncode:
        fails.append(area)
print('failed', fails)
sys.exit(1 if fails else 0)
