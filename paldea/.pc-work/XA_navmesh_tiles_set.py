"""XA: per-section streaming navmesh for ONE install set (or one slice of the map), for the player install.

Wraps XA_navmesh_stream_all.py `tiles` with a section filter, so an install can publish the navmesh of its first
outdoor set (Set 1: walk tiles 04_01 05_01) seconds after the SV copy is read, and build the rest behind it.
  XA_navmesh_tiles_set.py --tiles 04_01 05_01 --out DIR [--base ROMFS]      sections overlapping those tiles
  XA_navmesh_tiles_set.py --part K/N --out DIR [--base ROMFS]               every N-th non-empty section from K (parallel)
Section files and resident names are the same in every slice (name = SV ordinal), so slices never collide; block
scenes are written per slice as base + that slice's links: compose the slices' blocks with VY_bk_compose.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import XA_navmesh_stream_all as A  # noqa: E402


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--tiles', nargs='*')
    ap.add_argument('--part')
    ap.add_argument('--out', required=True)
    ap.add_argument('--base', default='D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')
    a = ap.parse_args(argv)
    orig = A.nonempty
    if a.tiles:
        import XA_navmesh as X
        wanted = X.section_uids([b for b, _ in X.tile_boxes(a.tiles).values()])
        A.nonempty = lambda tg, navs: [u for u in orig(tg, navs) if u in wanted]
    elif a.part:
        k, n = (int(v) for v in a.part.split('/'))
        A.nonempty = lambda tg, navs: orig(tg, navs)[k::n]
    return A.cmd_tiles(argparse.Namespace(area='p1_wrlv', out=a.out, base=a.base))


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
