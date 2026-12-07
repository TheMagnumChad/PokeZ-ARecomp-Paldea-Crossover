"""VQ95: loading class of a court run (FULL / PARTIAL) and the arrival load timeline behind it (read-only).

  VQ_load_class.py LABEL [LABEL ...]     e.g. vhn-91fx vhn-91fy

FULL means the game read the whole collision of court tile p1c0401 (895 chunks; usually p1c0501's 222 with it).
In every FULL run that whole-tile read comes as a bulk burst at the end of the arrival freeze (one frame of 7-13 s
near f3560). PARTIAL runs never get that burst: only the ~150-400 near chunks, for the whole run.
Prints per run: class, chunk counts, the court read bursts (seconds since host start), the freeze window and the
first Nemona motion read (the event set-up that follows arrival).
"""
import re
import sys
from pathlib import Path

QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
WHOLE = 895


def reads(label):
    out = []
    for line in (QA / label / 'romfs-reads.log').open(encoding='utf-8', errors='replace'):
        p = line.split()
        if len(p) >= 4 and p[3].isdigit():
            out.append((p[0], int(p[3])))
    return out


def freeze(label):
    """Longest single frame in the first 150 s (the arrival freeze) from the [vk] lines: (start s, end s, ms)."""
    best = None
    for line in (QA / label / 'game.log').open(encoding='utf-8', errors='replace'):
        m = re.match(r'\[vk\] t=([\d.]+) frame \d+ [\d.]+ fps max (\d+)ms', line)
        if m:
            t, mx = float(m[1]), int(m[2])
            if t < 150 and mx >= 2000 and (best is None or mx > best[2]):   # arrival: 60-120 s, one 2-13 s frame
                best = (t - mx / 1000, t, mx)
    return best


def classify(label):
    r = reads(label)
    court = [t for n, t in r if 'p1c0401_terrain/' in n and n.endswith('.trcol')]
    c0501 = sum(1 for n, _ in r if 'p1c0501_terrain/' in n and n.endswith('.trcol'))
    nemona = next((t for n, t in r if 'tr4003_00_friend' in n), None)
    bursts = []
    for t in court:
        if bursts and t - bursts[-1][1] <= 3000:
            bursts[-1][1], bursts[-1][2] = t, bursts[-1][2] + 1
        else:
            bursts.append([t, t, 1])
    return {'label': label, 'class': 'FULL' if len(court) >= WHOLE else 'PARTIAL', 'court0401': len(court),
            'c0501': c0501, 'bursts': bursts, 'freeze': freeze(label), 'nemona': nemona}


TILES = {'0401': 895, '0501': 222}   # whole-tile collision chunk counts (91fx, 85c2a, 91w ...)


def tile_class(text):
    """VQ96: class from the reads log text: unique collision chunks of 04_01 and 05_01. FULL = both whole tiles;
    PARTIAL otherwise (9s00: 0401 797/895 with every sea sub-block, 0501 10/222; 85c2n4: 0401 227, 0501 whole)."""
    import re
    got = {t: len(set(re.findall(rf'p1c{t}_terrain[0-9a-f]+\.trcol', text))) for t in TILES}
    full = all(got[t] >= n for t, n in TILES.items())
    return ('FULL' if full else 'PARTIAL'), got


def main(argv):
    for label in argv:
        c = classify(label)
        b = '  '.join(f'{n}@{a / 1000:.1f}-{z / 1000:.1f}s' for a, z, n in c['bursts'])
        fz = c['freeze']
        fz = f'freeze {fz[0]:.1f}-{fz[1]:.1f}s ({fz[2]} ms)' if fz else 'freeze ? (no [vk] lines: VK_PROF off)'
        nm = f"{c['nemona'] / 1000:.1f}s" if c['nemona'] else '-'
        print(f"{label}: {c['class']} court0401={c['court0401']} c0501={c['c0501']} bursts [{b}] {fz} nemona-motion {nm}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
