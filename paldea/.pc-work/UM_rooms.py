"""Import the missing rooms directly from the Violet room census."""
import argparse
from pathlib import Path

import FO_refcheck as fo
import KN_rooms as kn
import UF_doors as uf
from UF_doors import ce, du, oy

STAGE = uf.KN.parent / 'kn-04-um'
PROGRESS = Path('D:/Games/Paldea/temp/progress-UM.txt')


def targets():
    existing = {r['room'] for r in ce.read_json(uf.KN / 'fo-rooms.json') if not r['fo_missing']}
    pairs = {inside['source_zone']: (outside, inside) for outside, inside in uf.endpoints()[0]
             if inside['source_zone'] not in existing
             and uf.classify(outside, inside, {})[0] == 'blocked'}
    oy.require(len(pairs) == 14, 'The missing-room census changed')
    return {room: (f'p1_um{i:02}', inside, outside)
            for i, (room, (outside, inside)) in enumerate(sorted(pairs.items()), 1)}


def room_sources(room):
    catalog = du.inventory()['scenes']
    key = f'{du.bz.ROOM}{room}_/{room}.trscn'
    return du.room_scene_paths([catalog[key]['stored']])


def stage(check=False):
    stock = fo.default_stock()
    rows = []
    shared = {}
    for room, (area, inside, outside) in targets().items():
        out = STAGE / area
        if not out.exists() and not check:
            end = uf.endpoint(inside, outside, area)
            files, audit = du.room_files(room, [end], {}, area=area)
            ce.put_scene(files, ce.leaf_path(area), ce.leaf([]))
            kn.finish_room(area, room, files, audit, [], stock, output=STAGE)
            with PROGRESS.open('a', encoding='utf-8') as log:
                print(f'room {area} {out} published', file=log)
        manifest = du.checked_files(out)
        oy.require(manifest['room'] == room, f'UM source room changed for {area}')
        for logical, row in manifest['files'].items():
            oy.require(shared.setdefault(logical, row) == row, f'UM room conflict: {logical}')
        files, _ = fo.layers_from_roots([out / 'romfs'])
        report = fo.check(files, stock)
        oy.require(not (report['missing_refs'] or report['unreadable']),
                   f'{area}: {report["rows"][:2]}, {report["unreadable"][:2]}')
        rows.append(dict(room=room, area=area, fo_missing=0, references=report['references']))
    path = STAGE / 'fo-rooms.json'
    body = ce.json_bytes(rows)
    if path.exists() or check:
        oy.require(path.read_bytes() == body, 'UM room audit differs from the sealed stage')
    else:
        path.write_bytes(body)
    print(f'UM verified {len(rows)} rooms, {len(shared)} members')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'check'))
    stage(parser.parse_args().mode == 'check')
