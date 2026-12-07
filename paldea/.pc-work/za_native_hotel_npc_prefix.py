"""Stage an ordered prefix of the stock Hotel spawner for a matched Talk replay."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
from time import monotonic

from probe_world_resources import _Budget
from violet_scene_compose import object_graph
from violet_scene_stage import source_stamp
from za_native_hotel_npc_control import DECODED, IMAGE, PATH, read_verified_member
from za_native_hotel_npc_empty import ORIGINAL_COUNT, ORIGINAL_NODES, ORIGINAL_SHA, root_count_cell
from za_native_scene_delivery import LOOSE, ingredient, logical_file


def stage_prefix(payload, keep, budget):
    if len(payload) != DECODED or sha256(payload).hexdigest() != ORIGINAL_SHA:
        raise ValueError('Use the exact verified stock Hotel spawner.')
    reader, roots, at = root_count_cell(payload, ORIGINAL_COUNT, budget)
    stock = object_graph(reader, roots)
    kept = object_graph(reader, roots[:keep])
    if len(stock) != ORIGINAL_NODES or len(kept) != keep * 4:
        raise ValueError('The stock or retained root topology changed.')
    staged = payload[:at] + pack('<I', keep) + payload[at + 4:]
    actual, new_roots, new_at = root_count_cell(staged, keep, budget)
    restored = staged[:at] + pack('<I', ORIGINAL_COUNT) + staged[at + 4:]
    if (at != new_at or new_roots != roots[:keep] or object_graph(actual, new_roots) != kept
            or restored != payload):
        raise ValueError('The one-field edit changed an original root, descendant or offset.')
    return staged, at


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--keep', type=int, choices=(27, 40, 43, 45, 46, 47, 54), default=54)
    keep = parser.parse_args().keep
    label = f'npc-pre-{keep}'
    target = ingredient(label)
    if target.exists():
        raise ValueError('Use a fresh private placement-prefix directory.')
    budget = _Budget()
    budget.deadline = monotonic() + 15
    _, original, _, stamp = read_verified_member(budget)
    scene, at = stage_prefix(original, keep, budget)
    path = LOOSE / logical_file(PATH)
    report = {'kind': 'za_hotel_stock_prefix_control', 'logical_path': PATH,
              'relative_file': path.as_posix(), 'size': len(scene), 'sha256': sha256(scene).hexdigest(),
              'original_sha256': ORIGINAL_SHA, 'root_count_offset': at, 'retained_roots': keep,
              'original_root_count': ORIGINAL_COUNT, 'native_actor_identity_verified': False}
    with TemporaryDirectory(dir=target.parent, prefix=f'.{label}-') as name:
        stage = Path(name)
        if stage.parent != target.parent or stage.resolve(strict=True) != stage:
            raise ValueError('Use a direct private staging directory.')
        output = stage / path
        output.parent.mkdir(parents=True)
        output.write_bytes(scene)
        if (output.read_bytes() != scene or source_stamp(IMAGE) != stamp):
            raise ValueError('Private readback or original ROMFS stamp changed.')
        (stage / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        stage.rename(target)
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
