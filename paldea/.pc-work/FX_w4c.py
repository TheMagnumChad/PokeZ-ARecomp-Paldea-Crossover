"""Build four missing W4C receipts in an isolated sibling layer revision."""
import json
import os
from pathlib import Path
import shutil
import tempfile

import W4C_ground_models as C
import W4V_layers as L

TILES = ('04_00', '04_03', '09_08', '08_09')


def main():
    area = 'p1_wrld'
    source = L.layer_dir(area, 'w4c')
    target = source.with_name('w4c-fx1')
    if target.exists():
        raise SystemExit(f'revision exists: {target}')
    with tempfile.TemporaryDirectory(dir=source.parent, prefix='fx-') as folder:
        stage = Path(folder) / 'layer'
        shutil.copytree(source, stage, copy_function=os.link)
        plan = json.loads((stage / 'layer.json').read_bytes())
        for tile in TILES:
            receipt = stage / 'parts' / tile / 'rows.json'
            if receipt.exists() or tile in plan['plan']['block_links']:
                raise ValueError(f'{tile} already present in source')
            files, stats = C.build_tile(area, tile, write=False)
            if files or stats['blocks'] or stats['helper_material_files']:
                raise ValueError(f'{tile} differs from empty source receipt expectation')
            receipt.parent.mkdir(exist_ok=True)
            receipt.write_text(json.dumps({'stats': stats, 'rows': []}))
        stage.rename(target)


if __name__ == '__main__':
    main()
