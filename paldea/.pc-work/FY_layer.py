"""Mount an FS view and apply render controls to private copies."""
import json
from pathlib import Path
import os
import FT_light


def mount(value, data):
    import W4Z_layer
    area = value['area']
    if area == W4Z_layer.AREA:
        W4Z_layer.check(value)
    from FY_render import changes
    root = FT_light.world.W4_area_mount.STAGING
    manifest = json.loads((root / area / 'overlay/overlay-manifest.json').read_bytes())
    destinations = [row['relative_file'] for row in manifest['files']]
    destinations.append(manifest['registry_file'])
    for relative in destinations:
        if len(str(Path(data) / relative)) >= 260:
            raise ValueError(f'FY mounted path exceeds 259 characters: {relative}')
    state = FT_light.mount(value, data, link_readonly_assets=value.get('link_readonly_w4_assets') is True)
    for row in manifest['files']:
        path = Path(data) / row['relative_file']
        if path.suffix in ('.trmdl', '.trmtr'):
            patched = changes({path.as_posix(): path.read_bytes()})
            if patched:
                tmp = path.with_suffix('.fy')
                with tmp.open('xb') as stream:
                    stream.write(next(iter(patched.values())))
                os.replace(tmp, path)
    return state
