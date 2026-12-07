"""W8: dump every named pack (name, offset, size) for Violet and Z-A to the private D: area.

Directory metadata only; no payload opened. Output stays on D: (private game metadata).
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import DATA, read_metadata, _Budget

IMAGES = {
    'violet': DATA / 'violet/extracted/v400/romfs/romfs.bin',
    'za': DATA / 'za/romfs.bin',
}
OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\riding')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for title, image in IMAGES.items():
        report = read_metadata(image, _Budget(), select_packs=lambda name: True)
        rows = sorted(report['selected_pack_metadata'])
        path = OUT / f'{title}-pack-names.tsv'
        path.write_text(''.join(f'{n}\t{a}\t{w}\n' for n, a, w in rows), encoding='utf-8')
        print(title, report['directory_pack_count'], report['archive_pack_count'], len(rows), path)


if __name__ == '__main__':
    main()
