"""Inspect only the already indexed Violet Academy room parent and its exact sibling."""

from hashlib import sha256
import json
import re
from time import monotonic

from violet_scene_academy_owner_probe import OWNER, ROOM, ROOM_PREFIX, prior_camera
from violet_scene_bedroom_owner_probe import direct_dependencies
from violet_scene_bedroom_render_closure import verify_source_index
from violet_scene_dependencies import Archive, DATA, _Budget, archive_members, fnv
from violet_scene_enrollment_attribution import IMAGE, bounded
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp


OWNER_RECEIPT_SHA = 'd8f1170da6dd2c27a1109d45931867a827459fe5ee2579583502f3a548dd6440'
ENTRANCE_RECEIPT_SHA = 'b56e7fe5008653b30dba995d3bb1100582aa6592fc549ceff8cd286a0496d57f'
PACK_WIDTH = 100384
PACK_MEMBERS = 30
SIZE = 1552
PARENTS = {
    f'{ROOM_PREFIX}{ROOM}_/{ROOM}_0.trscn': '544bb7d27d0afeb4',
    f'{ROOM_PREFIX}{ROOM}_/{ROOM}_1.trscn': 'badf46bbcedcd80f',
}


def require(test, reason):
    if not test:
        raise ValueError(reason)


def sealed(name, expected):
    raw, _ = bounded(DATA / name, 64 * 1024)
    require(sha256(raw).hexdigest() == expected, 'academy_parent_prior_receipt_changed')
    return json.loads(raw)


def known_members():
    previous = sealed('violet-academy-owner-probe-02.json', OWNER_RECEIPT_SHA)
    entrance = sealed('violet-academy-entrance-probe-01.json', ENTRANCE_RECEIPT_SHA)
    camera, _ = prior_camera(entrance)
    rows = {row['logical_path']: row for row in previous['visible_member_witnesses']
            if row['status'] == 'exact_member_in_catalogue_owner' and row['catalogue_owners'] == [OWNER]
            and row['member_present_in_exact_camera_pack'] is True}
    require(previous['camera_owner'] == OWNER and previous['room_name_witness'] == ROOM
            and previous['source_unchanged'] is True and previous['camera_owner_members'] == PACK_MEMBERS
            and camera['indexed_pack_span'] == PACK_WIDTH and len(rows) == 14, 'academy_parent_same_owner_receipt_scope_changed')
    for path, key in PARENTS.items():
        row = rows[path]
        require(row['role'] == 'room_parent' and row['member_hash'] == f'{fnv(path):016x}' == key
                and row['member'] == {'pack': OWNER, 'member_hash': key, 'encoded_bytes': 382,
                                      'decoded_size_declared': SIZE, 'encoding': 'oodle'},
                'academy_parent_exact_two_root_identities_changed')
    return rows


def outgoing_rows(pointers, exact):
    result = []
    for row in pointers:
        paths = {path for path in (row['literal'], *row['candidate_paths']) if path in exact}
        result.append({'direction': 'outgoing_from_room_member', 'component': row['component'],
                       'node': row['node'], 'nested_slot': row['slot'], 'literal': row['literal'],
                       'previously_verified_same_owner_candidates': [
                           {'path': path, 'member_hash': exact[path]['member_hash'], 'role': exact[path]['role']}
                           for path in sorted(paths)],
                       'active_variant_verified': False})
    return result


def inspect_parent(data, path, budget, exact):
    shape, pointers = direct_dependencies(data, path, budget)
    return {'root_objects': shape['root_objects'], 'reachable_type_counts': shape['reachable_type_counts'],
            'pointer_scope': 'direct SubScene, ScriptComponent, and CollisionEventTriggerComponent fields',
            'outgoing_direct_typed_pointers': outgoing_rows(pointers, exact)}


def main():
    known = known_members()
    verify_source_index()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 12
    keys = {fnv(path) for path in known}
    require(len(keys) == len(known), 'academy_parent_known_path_key_collision')
    owners = archive_members(IMAGE, before[0], keys, budget)
    require(all(owners[key] == [OWNER] for key in keys), 'academy_parent_known_same_owner_members_changed')
    results = []
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER), (0, 0))[1] == PACK_WIDTH, 'academy_parent_exact_pack_width_changed')
        _, _, members = archive.read_pack(OWNER, maximum_width=PACK_WIDTH)
        require(len(members) == PACK_MEMBERS and keys <= members.keys(), 'academy_parent_exact_pack_inventory_changed')
        for path in PARENTS:
            key = fnv(path)
            expected = known[path]['member']
            require(archive.member(OWNER, key, decode=False)[0] == expected, 'academy_parent_exact_member_metadata_changed')
            member, data, refusal = read_member(archive, OWNER, key, SIZE)
            require(not refusal and len(data) == SIZE, 'academy_parent_exact_member_decode_refused')
            results.append(({'path': path, **member}, inspect_parent(data, path, budget, known)))
        require(archive.total_read == PACK_WIDTH, 'academy_parent_more_than_one_owner_read')
    require(source_stamp(IMAGE) == before, 'academy_parent_original_source_changed')
    (primary, primary_shape), (sibling, sibling_shape) = results
    print(json.dumps({'accepted_room_owner_receipt_sha256': OWNER_RECEIPT_SHA, 'owner': OWNER,
                      'primary_parent': dict(primary, **primary_shape),
                      'sibling_structure_control': dict(sibling,
                          same_decoded_bytes=sibling['decoded_sha256'] == primary['decoded_sha256'],
                          same_root_count_and_type_counts=(sibling_shape['root_objects'], sibling_shape['reachable_type_counts'])
                          == (primary_shape['root_objects'], primary_shape['reachable_type_counts']),
                          same_outgoing_direct_pointers=sibling_shape['outgoing_direct_typed_pointers']
                          == primary_shape['outgoing_direct_typed_pointers']),
                      'decoded_members': 2, 'owner_packs_opened': 1,
                      'incoming_mesagoza_activation_or_unlock_verified': False}, allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'violet_academy_parent_probe_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
