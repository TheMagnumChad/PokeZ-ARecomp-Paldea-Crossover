"""XW: apply / revert an XW patch (the '--- a/<unit>' + '@@' format of XW_hfr_check) to .pc-work generator files.
  XW_patch_apply.py apply  XW_region_first.patch [XW_tile_jobs.patch ...]   in this order
  XW_patch_apply.py check  XW_region_first.patch                           anchors only, writes nothing
  XW_patch_apply.py revert XW_tile_jobs.patch [XW_region_first.patch ...]   reverse order
apply: every unit's anchors must match exactly once (all units checked before any write); each unit's original bytes
are copied to D:/Games/Paldea/temp/xw/backup/<patch stem>/<unit> first (never overwritten if present), then the unit is
written with its own line endings. revert: the exact strip of the same hunks, refused unless it reproduces the backup.
"""
from pathlib import Path
import shutil
import sys

import XW_hfr_check as H

UNITS = ('W4C_ground_models.py', 'W4T_terrain.py', 'W4V_detail.py', 'W4V_grass.py', 'W4Town_towns.py',
         'W4_streamed_world.py', 'W4_regions.py', 'W4V_layers.py', 'W12_materialize.py')
H.COMPOSED = (*H.COMPOSED, *UNITS)
BACKUP = Path('D:/Games/Paldea/temp/xw/backup')


def run(mode, patches):
    for patch in patches:
        edits = H.read_edits((H.HERE / patch).read_bytes())
        done = {u: H.apply((H.HERE / u).read_bytes(), hunks, reverse=mode == 'revert') for u, hunks in edits.items()}
        if mode == 'check':  # (anchors only; writes nothing - a stacked patch is checked against the files on disk)
            print('check', patch, sorted(done))
            continue
        for unit, body in done.items():
            saved = BACKUP / Path(patch).stem / unit
            if mode == 'apply':
                saved.parent.mkdir(parents=True, exist_ok=True)
                if not saved.exists():
                    shutil.copyfile(H.HERE / unit, saved)
            elif body != saved.read_bytes():
                raise SystemExit(f'{unit}: revert does not reproduce {saved}')
        for unit, body in done.items():
            (H.HERE / unit).write_bytes(body)
        print(mode, patch, sorted(done))


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2:])
