"""Compare donor cliff placements and staged detail/W4C render parts per tile."""
import json
from collections import Counter
from pathlib import PurePosixPath

import W4T2_cliffs as fixture
import W4V_layers as layers
import W4_scene_write as scenes
import W4D_dlc_world as dlc


def models(body):
    result = Counter()
    for obj in scenes.parse(body)['objects']:
        for path in fixture._strings(obj):
            if path.endswith('.trmdl') and fixture.KEEP.match(PurePosixPath(path).stem) and 'fade_outside' not in path:
                result[(PurePosixPath(path).stem, obj['payload'])] += 1
    return result


def staged(area, tile):
    result = Counter()
    if area != 'p1_wrld':
        base = fixture.STAGING / area
        index = base / 'parts' / tile / 'rows.json'
        for row in json.loads(index.read_bytes())['rows']:
            if row['logical_path'].endswith('.trscn') and not row['logical_path'].endswith('_0.trscn'):
                result.update(models((base / 'overlay' / row['relative_file']).read_bytes()))
    for layer in ('detail', 'w4c'):
        root = fixture.STAGING / area / 'w4v' / layer
        index = root / 'parts' / tile / 'rows.json'
        if not index.exists():
            continue
        for row in json.loads(index.read_bytes())['rows']:
            path = row['logical_path']
            if path.endswith('.trscn') and not path.endswith('_0.trscn'):
                result.update(models(fixture._layer_read(root, row)))
    return result


def census():
    records = {}
    for area in ('p1_wrld', 'p1_dlc1', 'p1_dlc2'):
        region = layers.region(area)
        paths = {f"{region['unity']}/ter_{tile}_streaming_{band}_/ter_{tile}_streaming_{band}_0.trscn": tile
                 for tile in region['tiles'] for band in ('s', 'm', 'l', 'xl', 'xxl')}
        donors = layers.violet(paths, limit=512 << 20)
        counts = {tile: Counter() for tile in region['tiles']}
        for path, body in donors.items():
            if body:
                counts[paths[path]].update(models(body))
        far = Counter()
        if area in dlc.REGIONS:
            far = staged(area, dlc.REGIONS[area]['far'])
        for tile, source in counts.items():
            built = staged(area, tile)
            matched = far & (source-built)
            built.update(matched)
            far.subtract(matched)
            records[area + '/' + tile] = [sum(source.values()), sum(built.values()), sum((source-built).values())]
        print(area, [sum(v[i] for k,v in records.items() if k.startswith(area+'/')) for i in range(3)], flush=True)
    (fixture.OUT.parent / 'ER-census.json').write_text(json.dumps(records, indent=2))
    print(sorted(records.items(), key=lambda kv: (-kv[1][2], -kv[1][0]))[:10])


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', required=True, action='store_true')
    parser.parse_args()
    census()




