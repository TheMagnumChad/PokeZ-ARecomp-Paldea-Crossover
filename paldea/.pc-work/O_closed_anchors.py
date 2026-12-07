"""Three retained world poses and a private Batch 2 result writer."""

from hashlib import sha256
import json
from pathlib import Path
import re

from O_tile_places import tile

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')


def write_private(task, name, value):
    if not re.fullmatch(r'[A-Z][0-9]?', task) or Path(name).name != name:
        raise ValueError('Expected a task subdirectory and a single filename.')
    target = PRIVATE / 'chatgpt' / task / name
    if target.resolve() != target:
        raise ValueError('Output path redirects outside its expected location.')
    payload = (json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False) + '\n').encode()
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with target.open('xb') as stream:
            stream.write(payload)
    except FileExistsError:
        if target.read_bytes() != payload:
            raise
    return sha256(payload).hexdigest()


def anchors():
    import violet_paldea_atlas_world_fit as fit

    mesagoza, checked = fit.mesagoza.admission()
    if mesagoza != checked:
        raise ValueError('Mesagoza position cohorts differ.')
    road = fit.road_position()
    rows = [
        ('Poco Path Lighthouse', fit.lighthouse.admitted_position(), fit.lighthouse.SAMPLE_SHA, 'fly_landing'),
        ('South Road', (road.real, None, road.imag), fit.ROAD_RECEIPT, 'route_anchor'),
        ('Mesagoza South', mesagoza, fit.mesagoza.SAMPLE_RECEIPT, 'fly_landing'),
    ]
    return [dict(region='paldea', name=name, xyz=xyz, tile=tile(xyz[0], xyz[2]), receipt=receipt,
                 kind=kind, verified_unlock=None) for name, xyz, receipt, kind in rows]


if __name__ == '__main__':
    places = anchors()
    assert all(p['tile'] for p in places)
    print(json.dumps({'count': len(places), 'tiles': [p['tile'] for p in places],
                      'sha256': write_private('O', 'closed_anchors.json', places)}))
