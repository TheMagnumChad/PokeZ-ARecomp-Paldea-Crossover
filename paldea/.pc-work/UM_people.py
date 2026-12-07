"""Stage Violet room resident placements for the locally imported interiors."""
import argparse
import json

import DT_town_npcs as dt
import UM_rooms as rooms
from UF_doors import du, oy

LABEL = 'dt-um-room-people-01'
STAGE = dt.release_dir(LABEL)


def census():
    rows = []
    for room, (area, _, _) in rooms.targets().items():
        for path in rooms.room_sources(room):
            for i, node in enumerate(du.parsed(path)['objects']):
                for row in dt.humans(node):
                    key = dt.digest(f"{area}/{path}/{i}/{row['node']}".encode())[:13]
                    rows.append(dict(row, name=du.towns.root_name(node), scene=path, ordinal=i, area=area,
                                     town=room, id='npc_um_'+key, spawner='spawner_um_'+key))
    return rows


def verify():
    report = dt.check(LABEL)
    placements = json.loads(dt.checked(STAGE, 'placements.json', report['placements']))
    ids = {row['id']: row['spawner'] for row in placements}
    logical = dt.za.L['placement'] + '.bin'
    area = next(area for area, row in report['areas'].items() if row['mapped'])
    body = dt.checked(STAGE / area, logical, report['areas'][area]['files'][logical])
    table = dt.za.Schema(dt.za._za(dt.za.L['placement']+'.bfbs')).decode(body)
    actual = {}
    for group in table['values']:
        for row in group['root']:
            if row['id'] not in ids:
                continue
            for condition in row['appearingConditionList']:
                for spawner in condition['spawnerObjectInfoList']:
                    actual[row['id']] = spawner['objectName']
                    oy.require(spawner['createScenePath'] == './', 'UM spawner is not local to its room')
    oy.require(actual == ids, 'UM resident placement ids changed on readback')
    return report


def stage(check=False):
    if not STAGE.exists() and not check:
        requested = {area: [room] for room, (area, _, _) in rooms.targets().items()}
        dt.stage(LABEL, census(), requested, interior=True)
    report = verify()
    total = sum(row['mapped'] for row in report['areas'].values())
    pending = sum(row['pending'] for row in report['areas'].values())
    print(f'UM verified {total} interior NPC rows, {pending} pending')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'check'))
    stage(parser.parse_args().mode == 'check')
