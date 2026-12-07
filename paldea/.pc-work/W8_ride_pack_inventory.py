"""W8 (riding thread): read-only inventory of ride-related pack names in Violet 4.0.0 and Z-A.

Reads only each title's pack directory (arc/data.trpfd names + arc/data.trpfs offsets).
Writes full name lists to the private D: area; prints only counts and short name samples.
No game launch, no lock, no saves, no payloads opened.
"""
from collections import Counter
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import DATA, read_metadata, _Budget

IMAGES = {
    'violet': DATA / 'violet/extracted/v400/romfs/romfs.bin',
    'za': DATA / 'za/romfs.bin',
}
OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\riding\W8-ride-pack-inventory-01.json')
# pm1007 Koraidon, pm1008 Miraidon (species id stems per the Violet catalogue row pm1112 note
# are internal dev numbers, so keep both numbering families).
RIDE = re.compile(r'ride|mount|rider|pm1007|pm1008|pm1112|pm1111|koraidon|miraidon|lizard|'
                  r'glide|swim|dash|climb|vehicle|bike|wyrdeer|basculegion|sneasler|braviary|ursaluna', re.I)


def main():
    out = {}
    for title, image in IMAGES.items():
        if not image.exists():
            out[title] = {'missing': str(image)}
            continue
        budget = _Budget()
        report = read_metadata(image, budget, select_packs=lambda name: bool(RIDE.search(name)))
        rows = sorted(report['selected_pack_metadata'])
        out[title] = {'named_pack_count': report['named_pack_count'], 'ride_rows': rows,
                      'kinds': dict(Counter(Path(n.removesuffix('.trpak')).suffix or '(none)' for n, _, _ in rows))}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for title, rep in out.items():
        rows = rep.get('ride_rows', [])
        print(title, rep.get('named_pack_count'), len(rows), rep.get('kinds'))
        for name, _, width in rows[:400]:
            print('  ', name, width)
    print('out', OUT)


if __name__ == '__main__':
    main()
