"""W10D: Blender previews of a built uniform next to its stock Z-A base(s) and the Violet original.

blender -b --factory-startup --python W10D_preview.py -- <out_prefix> <za_root> <romfs> <sv_root> <spec> ...
spec = za:<trmdl rel>[:mode]   stock Z-A garment (from za_root)
     | new:<trmdl rel>[:mode]  built outfit (romfs over za_root: stock textures it points at come from za_root)
     | sv:<trmdl rel>:<mode>   Violet original (sv_root)
Views come from W10C_VIEWS (default front,side,back,q); private previews only.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W10C_preview as V  # noqa: E402
import za_trinity as zt  # noqa: E402


def main(argv):
    out, za, romfs, sv, specs = argv[0], argv[1], argv[2], argv[3], argv[4:]
    zt.set_override(za, romfs)
    sc = V.setup()
    objs = []
    side = float(os.environ.get('W10C_SIDE', '0.9'))
    for i, spec in enumerate(specs):
        kind, rel, *rest = spec.split(':')
        mode = rest[0] if rest and rest[0] else 'normal'
        base = {'za': za, 'new': za, 'sv': sv}[kind]
        # the stage patches the slot .trmmt colour tables of 'body' to the uniform cells (as W10C did)
        ov = {'body': {f'BaseColorIndex{n}': c for n, c in zip((1, 2, 3, 4), (29, 30, 31, 32))}} if kind == 'new' else None
        objs += V.load(os.path.join(base, rel), mode, set(), i * side, overrides=ov)
    views = tuple(os.environ.get('W10C_VIEWS', 'front,side,back,q').split(','))
    V.shoot(sc, objs, out, views)


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:])
