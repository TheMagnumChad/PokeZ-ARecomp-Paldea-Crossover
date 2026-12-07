"""XA: area-root composes for the rooms' navmesh links (XA_root_compose3 --area <room>), one per room in a slot job.
Rooms: the Academy set (p1_acad, p1_eh*) by default, or all rooms in D:/Games/Paldea/temp/xa/room-colliders.txt with --all.
Stack = SPEC's VH_EXTRA + the room's own staged layer (kn-03/<room>/romfs or store) + private/xa-roomnav-<room>-01/romfs.
Output private/xa-root-<room>-01 (mount LAST, after the room layer and its xa-roomnav stage). Resumable (skips existing).
Usage: XA_room_compose_batch.py SPEC [--all]"""
import subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
spec = sys.argv[1]
rows = [l.split() for l in Path('D:/Games/Paldea/temp/xa/room-colliders.txt').read_text().splitlines() if l.strip()]
if '--all' not in sys.argv:
    rows = [r for r in rows if r[0] == 'p1_acad' or r[0].startswith('p1_eh')]
fails = []
for area, src in rows:
    out = PRIV / f'xa-root-{area}-01'
    nav = next((p for p in (PRIV / f'xa-roomnav-{area}-03' / 'romfs', PRIV / f'xa-roomnav-{area}-02' / 'romfs', PRIV / f'xa-roomnav-{area}-01' / 'romfs') if p.is_dir()), PRIV / f'xa-roomnav-{area}-03' / 'romfs')   # v3 merged stage preferred
    if out.exists():
        continue
    if not nav.is_dir():
        print(area, 'SKIP: no room navmesh stage yet', flush=True)
        fails.append(area)
        continue
    layer = src.rsplit('/field_graphic/', 1)[0] if '/private/' in src else None
    cmd = [sys.executable, '-B', str(HERE / 'XA_root_compose3.py'), 'build', spec, str(out), '--area', area]
    cmd += ([layer] if layer else []) + [str(nav)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(area, 'ok' if r.returncode == 0 else 'FAIL', (r.stdout.strip().splitlines() or [r.stderr.strip()[-160:]])[-1][:160], flush=True)
    if r.returncode:
        fails.append(area)
print('failed/skipped', fails)
sys.exit(1 if fails else 0)
