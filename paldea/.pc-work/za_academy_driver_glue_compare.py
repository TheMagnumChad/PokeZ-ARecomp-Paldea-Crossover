"""Compare one exact Gare Driver plugin with the native-read Academy alias."""

from hashlib import sha256
import json
from posixpath import dirname, join, normpath
from time import monotonic

from violet_scene_bedroom_mother_actor import direct_strings, nested_reader
from violet_scene_compose import object_graph
from violet_scene_room_family import read_member
from violet_scene_station_assets import LAYER
from za_academy_actor_registration import (
    ACTOR_NUMBERED, CANONICAL, DECODED, DRIVER_NAME, DRIVER_SPAWNER, DRIVER_SPAWNER_SHA, DRIVER_STOCK_ROOT, GLUE_TYPE, ROOT_TYPE,
)
from za_academy_driver_message import HISTORIES, HOLD, TALK
from za_hotel_street_door_glue import WIRE_SLOTS, bounded_arena, inside
from za_native_driver_gare_owner import GARE, HISTORIES as GARE_HISTORY, OWNER, OWNER_SPAN, SPAWNERS
from za_native_hotel_elevator_message import SAFE_LABEL
from za_native_hotel_npc_template import FAMILY, GLUE
from za_native_hotel_pose import storage_widths
from za_native_hotel_talk_resident_owners import sealed
from za_native_scene_delivery import QA
from za_native_station_asset_identity import member_coverage
from za_native_station_third_consent_trace import archive_ranges, history
from za_native_trace_packs import INPUT, PRIVATE
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv
from violet_scene_stage import source_stamp


GARE_ROOT, GARE_ROOT_COUNT, GARE_MEMBER_BYTES = DRIVER_STOCK_ROOT, 3385, 3_894_792
GARE_MEMBER_SHA = '9b5fbdf730a77460f99905b57926f4dc5199fc1b04a82c96f344447da5ecbb34'
ACADEMY_MEMBER_SHA = '8c05ae8d5d59076acbb089af6a882db3f7139d61f2bee0eff4c1b0e675a68fc3'
ACADEMY_GLUE_SHA = '244cc8d1c73b9c806cb94ba8b1d305b02c89aa4301352ed48351ad2743b8e97b'


def placement_graph(payload, logical, ordinal, count, budget):
    reader = _Reader(memoryview(payload), budget)
    roots = reader.root.vector(4, count, required=True)
    if len(roots) != count:
        raise ValueError('The exact Driver member root count changed')
    root = roots[ordinal]
    graph = object_graph(reader, [root])
    node = graph[root]
    body = nested_reader(reader, node)
    direct = direct_strings(body.root) if body is not None else {}
    template = direct.get(2, '')
    target = normpath(template if template.startswith('world/') else join(dirname(logical), template))
    if (node[1] != ROOT_TYPE or len(graph) > 8 or (direct.get(0), direct.get(1)) != (DRIVER_NAME, FAMILY)
            or target != CANONICAL):
        raise ValueError('The exact named generic Driver placement no longer validates')
    return reader, root, graph


def placement_plugin(payload, logical, ordinal, count, budget):
    reader, root, graph = placement_graph(payload, logical, ordinal, count, budget)
    node = graph[root]
    plugins = [idx for idx, at in enumerate(node[5]) if graph[at][1] == GLUE_TYPE]
    result = {'placement_root_ordinal': ordinal, 'direct_glue_count': len(plugins)}
    if len(plugins) != 1:
        return None, result
    index, = plugins
    link = node[5][index]
    at, width = graph[link][2:4]
    leaf = reader.table(link)
    if (graph[link][5] or not 0 < width <= 512 or at % 4
            or storage_widths(leaf).get(1, 0) < 4 or leaf.pointer(1, required=True) != at - 4):
        return None, dict(result, node_path=[ordinal, index], blob_bytes=width)
    blob = bytes(reader.data[at:at + width])
    return blob, dict(result, node_path=[ordinal, index], blob_bytes=width, blob_sha256=sha256(blob).hexdigest())


def parameters(blob, budget):
    try:
        root = _Reader(memoryview(blob), budget).root
    except ValueError:
        budget.check()
        return {'bounded_plugin_root': False, 'same_verified_placement_guid': False, 'parameter_slots': []}
    fields = storage_widths(root)
    exact_guid = direct_strings(root).get(1) == GLUE
    result = {'bounded_plugin_root': True, 'present_slot_widths': fields,
              'same_verified_placement_guid': exact_guid, 'parameter_slots': []}
    if fields != {0: 4, 1: 4, 2: 4} or not exact_guid:
        return result
    guid_at = root.pointer(1, required=True)
    guid = (guid_at, guid_at + 4 + len(GLUE) + 1)
    spans = {slot: bounded_arena(root, slot, guid) for slot in WIRE_SLOTS}
    first, second = (spans[slot] for slot in WIRE_SLOTS)
    ambiguous = first is not None and second is not None and inside((first[0] - 4, first[1]), second[0] - 4, second[1])
    result['overlapping_candidate_arenas'] = ambiguous
    for slot, span in spans.items():
        row = {'slot': slot, 'bounded_arena_candidate': span is not None, 'nested_root_verified': False}
        result['parameter_slots'].append(row)
        if span is None or ambiguous:
            continue
        low, high = span
        arena = blob[low:high]
        row.update(arena_bytes=len(arena), arena_sha256=sha256(arena).hexdigest())
        try:
            nested = _Reader(memoryview(arena), budget).root
        except ValueError:
            budget.check()
            continue
        if not 0 < len(nested.slots) <= 12:
            continue
        row.update(nested_root_verified=True, nested_slot_widths=storage_widths(nested),
                   direct_identifier_shapes=[{'slot': field, 'bytes': len(name),
                                              'sha256': sha256(name.encode('ascii')).hexdigest()}
                                             for field, name in direct_strings(nested).items() if SAFE_LABEL.fullmatch(name)])
    return result


def compare(gare, academy, budget):
    if gare is None or academy is None:
        return {'status': 'exact_single_child_blob_withheld'}
    left, right = parameters(gare, budget), parameters(academy, budget)
    stock_slots = {row['slot']: row for row in left['parameter_slots']}
    academy_slots = {row['slot']: row for row in right['parameter_slots']}
    different = [slot for slot, row in stock_slots.items() if row['nested_root_verified']
                 and row['arena_sha256'] != academy_slots.get(slot, {}).get('arena_sha256')]
    if gare == academy:
        status = 'same_exact_glue_bytes'
    elif (different and all(row['same_verified_placement_guid'] and not row.get('overlapping_candidate_arenas')
                            for row in (left, right)) and stock_slots.keys() == academy_slots.keys()):
        status = 'different_bounded_donor_parameter_arena'
    else:
        status = 'difference_without_admitted_donor_parameter_arena'
    candidate = status == 'different_bounded_donor_parameter_arena'
    out = {'status': status, 'plugin_bytes_identical': gare == academy, 'gare_parameters': left,
           'academy_parameters': right, 'structurally_distinct_bounded_nested_donor_slots': different,
           'whole_donor_blob_future_candidate': candidate}
    if candidate:
        out['future_payload_operation'] = ('equal_size_vector_body_substitution' if len(gare) == len(academy)
                                           else 'requires_aligned_new_vector_and_pointer_readback')
    return out


def accepted_receipts():
    history(HOLD, HISTORIES[HOLD], authored_prefix='unified-za-')
    for run in (HOLD, TALK):
        native = json.loads(sealed(QA / run / 'receipt.json', HISTORIES[run][1]))
        fixture = native['academy_area_registry']['stock_actor_fixture']
        proof = fixture['driver_name_control']
        if (native['exit_code'] != 0 or not fixture['passed'] or proof['stock_driver_name'] != DRIVER_NAME
                or proof['renamed_sha256'] != ACADEMY_MEMBER_SHA or not all(proof[k] is True for k in (
                    'runtime_digest_scene_verified', 'runtime_digest_renamed_actor_verified', 'driver_outfit_whole_after_placement'))):
            raise ValueError('The reviewed Academy Driver alias or native readback changed')
    gare = json.loads(sealed(PRIVATE / 'runs/paldea-za-native-driver-gare-owner-04/child.log', DRIVER_SPAWNER_SHA))
    selected, = [row for row in gare['exact_colocated_members'] if row['logical_path'] == DRIVER_SPAWNER]
    exact = {'logical_path': DRIVER_SPAWNER, 'root_ordinal': GARE_ROOT, 'placement_name': DRIVER_NAME}
    if (gare['scene_owner'] != OWNER or gare['candidate_member_owners'][DRIVER_SPAWNER] != [OWNER]
            or gare['exact_driver_related_name_token_candidates']['review'].count(exact) != 1
            or (selected['direct_root_count'], selected['member']['decoded_size_declared'], selected['member']['decoded_sha256'])
            != (GARE_ROOT_COUNT, GARE_MEMBER_BYTES, GARE_MEMBER_SHA)):
        raise ValueError('The exact co-located stock Gare Driver projection changed')
    return selected


def load_pair():
    prior = accepted_receipts()
    start, width = OWNER_SPAN
    reads = archive_ranges(history(GARE, GARE_HISTORY[GARE], authored_prefix='unified-za-')[1])
    if (1705, start, start + width, 55638) not in reads:
        raise ValueError('The complete observed Gare owner request changed')
    academy = sealed(QA / HOLD / 'data' / LAYER / ACTOR_NUMBERED, ACADEMY_MEMBER_SHA, DECODED)
    if len(academy) != DECODED:
        raise ValueError('The exact mounted Academy Driver alias width changed')
    image = INPUT / 'za/romfs.bin'
    stamp, budget = source_stamp(image), _Budget()
    budget.deadline = monotonic() + 20
    key = SPAWNERS[DRIVER_SPAWNER]
    if (image.resolve(strict=True) != image or fnv(DRIVER_SPAWNER) != key
            or archive_members(image, stamp[0], {key}, budget)[key] != [OWNER]):
        raise ValueError('The exact Gare member does not have its one sealed owner')
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        if archive.packs.get(fnv(OWNER)) != OWNER_SPAN:
            raise ValueError('The exact Gare pack range changed')
        archive.read_pack(OWNER, maximum_width=width)
        coverage = member_coverage(archive, OWNER, DRIVER_SPAWNER, reads)
        member, gare, refusal = read_member(archive, OWNER, key, GARE_MEMBER_BYTES)
        if (refusal or member != prior['member'] or not coverage or coverage['encoded_size'] != member['encoded_bytes']
                or set(archive.opened) != {OWNER} or archive.total_read != width or source_stamp(image) != stamp):
            raise ValueError('The exact driver member or fully covered staged source changed')
    return gare, academy, budget, prior


def main():
    gare, academy, budget, prior = load_pair()
    stock, a = placement_plugin(gare, DRIVER_SPAWNER, GARE_ROOT, GARE_ROOT_COUNT, budget)
    mounted, b = placement_plugin(academy, ACTOR_NUMBERED, 0, 1, budget)
    if b.get('blob_sha256') != ACADEMY_GLUE_SHA or b['blob_bytes'] != 104:
        raise ValueError('The Academy alias no longer carries the verified original placement plugins')
    print(json.dumps({'kind': 'za_academy_driver_exact_placement_glue_compare', 'stock_member_sha256': GARE_MEMBER_SHA,
                      'academy_member_sha256': ACADEMY_MEMBER_SHA, 'stock_projection_sha256': DRIVER_SPAWNER_SHA,
                      'academy_hold_receipt_sha256': HISTORIES[HOLD][1], 'academy_talk_receipt_sha256': HISTORIES[TALK][1],
                      'stock_typed_parent_link_observed': prior['exact_typed_parent_link_observed'], 'gare_plugin': a,
                      'academy_plugin': b, **compare(stock, mounted, budget), 'bubble_binding_verified': False,
                      'archive_payload_bytes_read': OWNER_SPAN[1], 'payload_emitted': False, 'replacement_performed': False}), flush=True)


if __name__ == '__main__':
    main()
