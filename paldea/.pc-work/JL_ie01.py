"""JL private replay of the IE tf21 trainer stage on the composed W4T mainland."""
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import EW_fix8
import W21_runtime
import za_w4_area_layer
import za_w12_for_w17


def checked(path, expected):
    body = path.read_bytes()
    if hashlib.sha256(body).hexdigest() != expected:
        raise ValueError(f'Staged file changed: {path}')
    return body


def mount(value, data):
    data = Path(data)
    if (data / 'mods').exists():
        raise ValueError('Expected fresh replay directory')
    world, trainers = map(Path, value['overlays'])
    for stage, digest in zip((world, trainers), value['manifest_sha256'], strict=True):
        manifest_path = Path(value['world_manifest']) if stage == world and 'world_manifest' in value else stage / 'overlay-manifest.json'
        manifest = json.loads(checked(manifest_path, digest))
        for row in manifest['files']:
            relative = row['relative_file']
            source = Path(W21_runtime.long_name(stage / relative))
            target = Path(W21_runtime.long_name(data / relative))
            target.parent.mkdir(parents=True, exist_ok=True)
            checked(source, row['sha256'])
            if stage == world and source.suffix != '.trscn':
                os.link(source, target)
            else:
                shutil.copyfile(source, target)
        if stage == world:
            registry = Path(manifest['registry_file'])
            target = data / registry
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(checked(world / registry, manifest['registry_sha256']))
            romfs = next(p for p in target.parents if p.name == 'romfs')
            for path, body in za_w4_area_layer.route('p1_wrlv', value['travel_position']).items():
                dest = romfs / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open('xb') as stream:
                    stream.write(body)
        else:
            W21_runtime.link_world_root(data, manifest['root_links'])
    za_w12_for_w17.mount(data)
    EW_fix8.mount(value, data)
    return {'area': 'p1_wrlv', 'trainer': value['trainer']}


if __name__ == '__main__':
    import run_unified_za_qa as qa
    qa.LAYERS['jl_ingredient'] = 'JL_ie01'
    raise SystemExit(qa.main(Path(sys.argv[1])))
