"""Inspect the exact 14 placement roots inside the positive staged Hotel prefix."""

from hashlib import sha256
import json
import re
from struct import pack

from probe_world_resources import _Budget
from violet_scene_compose import object_graph
from za_native_hotel_actor_spawner_join import COLLISION_TYPE, GLUE_TYPE, OBJECT_TYPE, ROOT_TYPE
from za_native_hotel_npc_control import DECODED, PATH
from za_native_hotel_npc_empty import ORIGINAL_COUNT, ORIGINAL_SHA, root_count_cell
from za_native_hotel_spawner_groups import NAME as GROUP_NAME, root_name
from za_native_scene_delivery import prepared


INGREDIENT = 'npc-pre-54'
STAGED_SHA = 'e04db011e58f1675d8a5a1f38d87ef8a5495fe7e9a985e52042017c308baefd4'
ROOT_FIELD = 52
LOWER, UPPER = 40, 54
LABEL = re.compile(r'spawner_t1_i001_[a-zA-Z0-9_]{1,96}\Z')


def inspect_bracket(payload, budget):
    if len(payload) != DECODED or sha256(payload).hexdigest() != STAGED_SHA:
        raise ValueError('Use the exact positive 54-root staged Hotel control')
    reader, staged, at = root_count_cell(payload, UPPER, budget)
    restored = payload[:at] + pack('<I', ORIGINAL_COUNT) + payload[at + 4:]
    if at != ROOT_FIELD or sha256(restored).hexdigest() != ORIGINAL_SHA:
        raise ValueError('Changing the sole count word must restore the exact original stock spawner')
    _, original, original_at = root_count_cell(restored, ORIGINAL_COUNT, budget)
    if original_at != at or original[:UPPER] != staged:
        raise ValueError('The retained prefix roots must be the exact ordered original roots')
    roots = staged[LOWER:UPPER]
    graph = object_graph(reader, roots)
    if len(graph) != 4 * (UPPER - LOWER):
        raise ValueError('The bounded bracket must contain the original repeated four-node shape')
    rows = []
    for ordinal, root in enumerate(roots, LOWER):
        glue, obj = graph[root][5]
        collision, = graph[obj][5]
        if ([graph[n][1] for n in (root, glue, obj, collision)] != [ROOT_TYPE, GLUE_TYPE, OBJECT_TYPE, COLLISION_TYPE]
                or graph[glue][5] or graph[collision][5]):
            raise ValueError('A bracket root no longer has its proved original typed children')
        text = root_name(reader, root)
        row = {'original_root_ordinal': ordinal, 'direct_placement_label': text if LABEL.fullmatch(text) else None}
        match = GROUP_NAME.fullmatch(text)
        if match:
            row.update(prefix=match[1], numeric_id=match[2], instance_suffix=match[3])
        rows.append(row)
    return rows


def main():
    metadata, _, payload = prepared(INGREDIENT)
    if ((metadata['logical_path'], metadata['sha256'], metadata['original_sha256'], metadata['retained_roots'],
         metadata['original_root_count'], metadata['root_count_offset']) !=
            (PATH, STAGED_SHA, ORIGINAL_SHA, UPPER, ORIGINAL_COUNT, ROOT_FIELD)):
        raise ValueError('The exact sealed positive prefix manifest changed')
    rows = inspect_bracket(payload, _Budget())
    print(json.dumps({'staged_ingredient': INGREDIENT, 'logical_path': PATH, 'staged_sha256': STAGED_SHA,
                      'original_sha256_restored': ORIGINAL_SHA, 'inspected_zero_based_roots': [LOWER, UPPER - 1],
                      'common_shape': ['ObjectTemplate', 'GluePlugin', 'SceneObject', 'CollisionComponent'],
                      'placements': rows, 'balanced_next_prefix_count': (LOWER + UPPER) // 2,
                      'placement_conditions_or_actor_identity_verified': False, 'archive_pack_payloads_read': 0},
                     indent=2), flush=True)


if __name__ == '__main__':
    main()
