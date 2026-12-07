"""W4Z layer for run_unified_za_qa: mount the staged Area Zero area p1_az0b and route the private travel row into it.

value = {'area': 'p1_az0b', 'travel_position': [x, y, z], 'link_readonly_w4_assets': True}
The non-scene W4Z assets are hard-linked from the sealed D: stage (BU_w6c_growth.md a03 method, W4_area_mount); scenes,
the registry, travel tables and saves stay private copies. Only p1_az0b is accepted, so this layer cannot mount or
alter another stage.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
AREA = 'p1_az0b'


def check(value):
    if value.get('area') != AREA:
        raise ValueError(f'W4Z layer mounts only {AREA}')
    pos = value.get('travel_position')
    if not (isinstance(pos, list) and len(pos) == 3 and all(isinstance(v, (int, float)) for v in pos)):
        raise ValueError('travel_position must be [x, y, z]')
    import W4_area_mount
    manifest = json.loads((W4_area_mount.STAGING / AREA / 'overlay' / 'overlay-manifest.json').read_text())
    if manifest.get('kind') != 'w4z_area_zero' or manifest.get('failed_parts'):
        raise ValueError('p1_az0b is not a complete W4Z stage (rerun the W4Z st01 slot spec)')
    return manifest


def mount(value, data):
    manifest = check(value)
    import za_w4_area_layer
    state = za_w4_area_layer.mount({'area': AREA, 'travel_position': value['travel_position']}, data,
                                   link_readonly_assets=value.get('link_readonly_w4_assets') is True)
    state.update(mode='w4z', blocks=manifest['blocks'], colliders=manifest['colliders'], jewel=manifest.get('jewel'),
                 lodset=manifest.get('lodset'))
    return state


def dry_check(value):
    manifest = check(value)
    from za_w4_area_layer import route
    return {'area': AREA, 'files': len(manifest['files']), 'blocks': manifest['blocks'],
            'colliders': manifest['colliders'], 'tables': len(route(AREA, value['travel_position']))}
