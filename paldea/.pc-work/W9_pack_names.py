"""W9 (boss battles): read-only dump of pack names in the private Z-A and Violet romfs images.

Reads only each image's pack directory. Writes name lists to the private D: area.
No game launch, no lock, no saves, no payload decode.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import DATA, read_metadata, _Budget

from sv_source import fixture_or_selected
OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w9')


def pack_names(image):
    return read_metadata(image, _Budget(), select_packs=lambda name: True)


def main():
    donor = fixture_or_selected()
    for key, image, base in (('za', DATA / 'za/romfs.bin', OUT),
                             (donor.edition, donor.romfs, donor.workspace(OUT))):
        report = pack_names(image)
        rows = sorted(report['selected_pack_metadata'])
        base.mkdir(parents=True, exist_ok=True)
        (base / f'W9-{key}-pack-names-01.json').write_text(json.dumps(rows), encoding='utf-8')
        print(key, report['named_pack_count'], len(rows))


if __name__ == '__main__':
    main()
