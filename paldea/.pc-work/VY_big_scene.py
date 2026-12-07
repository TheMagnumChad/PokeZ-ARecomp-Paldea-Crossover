"""VY: read/compose large generated scenes without editing the toolkit. The resource reader
(private/resource-reader-source-15fd201/tools/trinity_resource_metadata.py) caps one decoded scene at MAX_BYTES 4 MB
(MAX_TOTAL_BYTES 16 MB, MAX_OBJECTS 256) and raises DescriptorError('decoded_byte_limit_or_type'); probe_world_resources
and violet_scene_compose import that 4 MB as their own MAX_BYTES. It raises (no silent truncation). No SV input scene comes
near it (largest 0.36 MB, max 118 roots over 343 band/town/place scenes); only our own generated area stages exceed it
(28 files: Mesagoza p1_msc1 7.4 MB and its variants), which only re-reading tools hit. lift() raises the caps in-process.
Usage: import VY_big_scene; VY_big_scene.lift()   |   VY_big_scene.py --test (re-reads p1_msc1 via the composer)"""
import sys

BIG = 256 << 20


def lift():
    import probe_world_resources as P          # puts the reader source on sys.path
    import tools.trinity_resource_metadata as M
    import violet_scene_compose as VC
    M.MAX_BYTES, M.MAX_TOTAL_BYTES, M.MAX_OBJECTS = BIG, BIG * 4, 1 << 20
    P.MAX_BYTES = BIG
    VC.MAX_BYTES, VC.OBJECT_LIMIT, VC.NODE_LIMIT = BIG, 1 << 20, 1 << 22


if __name__ == '__main__':
    lift()
    import VY_mesagoza_templates as M
    print(M.build())
