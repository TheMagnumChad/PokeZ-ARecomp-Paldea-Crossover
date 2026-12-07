"""Stage the IJ mainland placement correction from a private TM-to-XYZ map."""

import json
import sys
from pathlib import Path
from shutil import copyfile

import IJ_tms as ij


def stage(coordinates):
    source = ij.ROOT / 'tm-03'
    target = ij.ROOT / 'tm-04'
    ij.require(not target.exists(), f'{target} exists')
    manifest = ij.checked(source)
    moves = {int(tm): xyz for tm, xyz in json.loads(coordinates.read_bytes()).items()}
    mainland = {p['tm']: p for p in manifest['pickups'] if p['area'] == 'p1_wrlv'}
    ij.require(set(moves) <= mainland.keys(), 'coordinate patch includes a non-mainland pickup')
    for tm, xyz in moves.items():
        mainland[tm]['xyz'] = xyz

    pickups, stores = manifest['pickups'], manifest['stores']
    updated = {'romfs/' + rel: body for rel, body in
               (ij.npc_tables(pickups) | ij.point_scenes(pickups, stores)).items()}
    ij.require(updated.keys() <= manifest['files'].keys(), 'replacement file absent from tm-03')
    if manifest['test']['tm'] in moves:
        manifest['test']['xyz'] = moves[manifest['test']['tm']]
    for rel, expected in manifest['files'].items():
        old = ij.long(source / rel)
        ij.require(ij.digest(old.read_bytes()) == expected, f'tm-03 hash mismatch: {rel}')
        new = ij.long(target / rel)
        new.parent.mkdir(parents=True, exist_ok=True)
        if rel in updated:
            new.write_bytes(updated[rel])
            manifest['files'][rel] = ij.digest(updated[rel])
        else:
            copyfile(old, new)
    manifest.update(revision='tm-04', mainland_pickups_repositioned=sorted(moves))
    (target / 'manifest.json').write_bytes(ij.encode_json(manifest))
    ij.checked(target)
    print(f'tm-04 staged, moved {len(moves)} mainland pickups')


if __name__ == '__main__':
    stage(Path(sys.argv[1]))
