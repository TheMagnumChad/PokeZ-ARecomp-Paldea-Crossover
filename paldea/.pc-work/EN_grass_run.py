"""Mount the retained grass run with BD's Poco landing in a fresh private QA directory."""
from pathlib import Path
import shutil
import sys

import run_unified_za_qa as qa
from za_w4_area_layer import PRIVATE, route


def mount(value, data):
    src = PRIVATE / 'unified-za-qa/w4v-grass-poco-a01/data/mods'
    if not (src / 'violet-station-assets/romfs/world/scene/parts/field/w4v_grass/p1_wrld/05_02').is_dir():
        raise ValueError('Retained Poco grass tile missing')
    tables = route(value['area'], value['travel_position'])
    dest = data / 'mods'
    shutil.copytree(src, dest, dirs_exist_ok=True)
    for logical, payload in tables.items():
        path = dest / 'academy-area-registry/romfs' / logical
        if not path.is_file():
            raise ValueError(f'Missing retained travel table {logical}')
        path.write_bytes(payload)
    return {'area': value['area'], 'arrival': value['travel_position'], 'source': src.parent.parent.name}


if __name__ == '__main__':
    qa.LAYERS['w4_area_ingredient'] = 'EN_grass_run'
    raise SystemExit(qa.main(Path(sys.argv[1])))
