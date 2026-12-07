"""Stage a standalone ride-form encounter at the stock WZ1 Fletchling point."""
from copy import deepcopy
from pathlib import Path

import W9_boss_build as boss
from W9_flat_write import encode


def stage(root, species):
    es, encounters, _ = boss.za_table('encount')
    ss, spawners, _ = boss.za_table('spawner')
    rows = boss.find_rows(encounters)
    spawner = boss.find_rows(spawners)['id_spn_a0102_w01_v01_012'][1]
    entries = spawner['encountDataInfoList']
    assert entries
    for i, entry in enumerate(entries):
        group, original = rows[entry['encountDataId']]
        ride = deepcopy(original)
        ride.update(id=f'ect_gk_{species}_{i}', devNo=species, formNo=1)
        assert ride['id'] not in rows
        group['root'].append(ride)
        entry['encountDataId'] = ride['id']
    for name, schema, data in [('encount', es, encounters), ('spawner', ss, spawners)]:
        payload = encode(schema, data)
        assert schema.decode(payload, enum_names=False) == data
        path = root / (boss.T[name] + '.bin')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)


if __name__ == '__main__':
    for species in (998, 999):
        stage(Path('D:/Games/Paldea/pc-agent-20261114/private/GK') / f'spawn-{species}/romfs', species)
