"""Stage only original Hotel placement root 46 in the normal QA identity layer."""

from hashlib import sha256
import json
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory

from probe_world_resources import _Budget
from violet_scene_compose import object_graph
from za_native_hotel_npc_activation_slots import INGREDIENT as PREFIX, LABELS, ROOT_FIELD, STAGED_SHA
from za_native_hotel_npc_control import DECODED, PATH as SPAWNER
from za_native_hotel_npc_empty import ORIGINAL_COUNT, ORIGINAL_NODES, ORIGINAL_SHA, root_count_cell
from za_native_hotel_npc_subset import relocate_root_vector
from za_native_hotel_spawner_groups import root_name
from za_native_scene_delivery import fnv_words, ingredient, prepared


NAME = 'npc-r46'
ORDINAL = 46
PREFIX_COUNT = 47
LABEL = LABELS[ORDINAL]


def build(prefix, budget):
    if len(prefix) != DECODED or sha256(prefix).hexdigest() != STAGED_SHA:
        raise ValueError('Use the sealed 47-root stock spawner prefix')
    _, retained, at = root_count_cell(prefix, PREFIX_COUNT, budget)
    original = prefix[:at] + pack('<I', ORIGINAL_COUNT) + prefix[at + 4:]
    if at != ROOT_FIELD or sha256(original).hexdigest() != ORIGINAL_SHA:
        raise ValueError('The one-word restoration did not recover the exact stock spawner')
    reader, roots, root_at = root_count_cell(original, ORIGINAL_COUNT, budget)
    if (at != root_at or retained != roots[:PREFIX_COUNT] or len(object_graph(reader, roots)) != ORIGINAL_NODES
            or root_name(reader, roots[ORDINAL]) != LABEL):
        raise ValueError('Expected the exact untouched stock list and ordinal 46 placement')
    scene, edit = relocate_root_vector(original, reader, at, [roots[ORDINAL]], budget)
    words = edit['original_vector_words']
    restored = scene[:at] + pack('<2I', *words) + scene[at + 8:]
    if restored != original or sha256(restored).hexdigest() != ORIGINAL_SHA:
        raise ValueError('Restoring the two disjoint root-vector words must recover the original stock file')
    return scene, {**edit, 'edited_byte_ranges_half_open': [[at, at + 4], [at + 4, at + 8]],
                   'restored_original_sha256': ORIGINAL_SHA}


def main():
    target = ingredient(NAME)
    if target.exists():
        raise ValueError('Use a fresh private root-46 stage')
    meta, relative, prefix = prepared(PREFIX)
    if (meta['kind'], meta['logical_path'], meta['sha256'], meta['original_sha256'], meta['retained_roots'],
            meta['original_root_count'], meta['root_count_offset']) != (
            'za_hotel_stock_prefix_control', SPAWNER, STAGED_SHA, ORIGINAL_SHA, PREFIX_COUNT, ORIGINAL_COUNT, ROOT_FIELD):
        raise ValueError('Expected the sealed stock 47-root source manifest')
    scene, edit = build(prefix, _Budget())
    report = {'kind': 'za_hotel_stock_single_root_control', 'logical_path': SPAWNER, 'relative_file': relative.as_posix(),
              'size': len(scene), 'sha256': sha256(scene).hexdigest(), 'fnv_word_digest': fnv_words(scene),
              'source_prefix_ingredient': PREFIX, 'source_prefix_sha256': STAGED_SHA,
              'original_root_count': ORIGINAL_COUNT, 'retained_roots': 1, 'original_root_ordinal': ORDINAL,
              'direct_placement_label': LABEL, 'vector_edit': edit, 'archive_payloads_read': 0,
              'actor_identity_or_activation_verified': False}
    with TemporaryDirectory(dir=target.parent, prefix=f'.{NAME}-') as name:
        stage = Path(name)
        if stage.parent != target.parent or stage.resolve(strict=True) != stage:
            raise ValueError('Expected direct private staging')
        output = stage / relative
        output.parent.mkdir(parents=True)
        with output.open('xb') as stream:
            stream.write(scene)
        if output.read_bytes() != scene:
            raise ValueError('The staged single-root file changed before publication')
        (stage / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        stage.rename(target)
    print(json.dumps({'ingredient': NAME, **report}), flush=True)


if __name__ == '__main__':
    main()
