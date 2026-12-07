"""Stage IJ tm-03 with the two disabled store TMs withheld."""
import sys

import IJ_tms2 as previous

ij = previous.ij
ij.OUT, ij.PRICE = ij.ROOT / 'tm-03', ij.ROOT / 'price-05'
ij.TEXT = 'tm-text-03'


def item_rows(split):
    table, converted, missing = previous.item_rows(split)
    for row in split:
        if row['tm'] in (130, 203):
            row.update(withheld=True, move_work='disabled (moves-05)')
    return table, converted, missing


def build():
    files, manifest = previous.build()
    manifest.update(revision='tm-03', moves_manifest_sha256=ij.digest(
        (ij.MOUNT_MOVES / 'overlay-manifest.json').read_bytes()))
    files['manifest.json'] = ij.encode_json(manifest)
    return files, manifest


if __name__ == '__main__':
    ij.item_rows, ij.build = item_rows, build
    {'stage': previous.stage, 'check': ij.check}[sys.argv[1]]()
