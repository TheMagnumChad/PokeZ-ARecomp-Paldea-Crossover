"""W4 (Claude-2): read-only fetch of Violet terrain material inputs to a private D: probe folder.
Usage: W4_terrain_fetch.py <out_dir> <tile> [<tile>...]   (global splat arrays always included)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from W4_streaming_tree import resolve, donor_image
from probe_world_resources import _Budget
G = 'field_graphic/terrain_splat_tex/'
GLOBAL = [G + 'global_color_layer_array/global_color_layer_array.bntx',
          G + 'global_normal_layer_array/global_normal_layer_array.bntx',
          G + 'global_splatST_params/global_splatST_params.bntx']

def main(out, *tiles):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    paths = list(GLOBAL)
    for t in tiles:
        base = f'field_graphic/terrain/terrain_{t}/ter_{t}'
        paths += [base + s for s in ('_splat_alpha.bntx', '_normalmap.bntx', '_heightmap.bntx', '.trmtr')]
    got = resolve(donor_image(), paths, _Budget())
    for p in paths:
        b = got.get(p)
        print(p, None if b is None else len(b))
        if b is not None:
            (out / Path(p).name).write_bytes(bytes(b))

if __name__ == '__main__':
    main(*sys.argv[1:])
