"""XA: room navmeshes (XA_room_nav3) for an install: workspace output + per-room split.

  XA_room_nav_batch4.py --out-root DIR --rooms p1_ekhm [p1_acad ...] | --rooms all [--except p1_ekhm]
                        --roots ROOT [ROOT ...]
Rooms 'all' = the imported_port_room column of the xb9 real-entrance table (D:/Games/Paldea/temp/xb/
sv-real-entrances-xb9.tsv, 55 rooms). Each room's converted colliders are looked up as
field_graphic/paldea_scene/<room>_terrain under every romfs below the given roots (the install's kn-rooms output
{private}/kn-03 and ek5-opening output for the house). Output DIR/<room> per room (resumable: an existing room dir is
skipped), so the house can be its own Set 1 step and the rest one later step.
"""
import argparse
import csv
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
XB9 = Path('D:/Games/Paldea/temp/xb/sv-real-entrances-xb9.tsv')


def room_list():
    with XB9.open(encoding='utf-8') as fh:
        return sorted({r['imported_port_room'] for r in csv.DictReader(fh, delimiter='\t') if r.get('imported_port_room')})


def romfs_with(room, roots):
    for root in roots:
        for d in Path(root).rglob(f'{room}_terrain'):
            if d.parent.name == 'paldea_scene':
                return str(d.parents[2])                  # .../romfs
    return None


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-root', required=True)
    ap.add_argument('--rooms', nargs='+', required=True)
    ap.add_argument('--except', dest='skip', nargs='*', default=[])
    ap.add_argument('--roots', nargs='+', required=True)
    a = ap.parse_args(argv)
    rooms = room_list() if a.rooms == ['all'] else a.rooms
    rooms = [r for r in rooms if r not in a.skip]
    fails = []
    for room in rooms:
        out = Path(a.out_root) / room
        if out.exists():
            continue
        src = romfs_with(room, a.roots)
        if not src:
            print(room, 'FAIL no colliders under the roots', flush=True)
            fails.append(room)
            continue
        r = subprocess.run([sys.executable, '-B', str(HERE / 'XA_room_nav3.py'), 'build', '--area', room,
                            '--extra', src, '--out', str(out)], capture_output=True, text=True)
        ok = r.returncode == 0
        print(room, 'ok' if ok else 'FAIL', (r.stdout.strip().splitlines() or [r.stderr.strip()[-160:]])[-1][:160], flush=True)
        if not ok:
            fails.append(room)
    print('failed', fails)
    return 1 if fails else 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
