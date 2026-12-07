"""Resolve one stock actor's named character owners to exact covered logical members."""

from hashlib import sha256
import json
from time import monotonic

from probe_world_resources import DescriptorError, _Budget, _Reader, fnv, inspect
from violet_scene_dependencies import Archive, archive_members
from violet_scene_enrollment_attribution import bounded
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_hotel_actor_trace import ARCHIVE, QUIET, STOCK, read_history
from za_native_station_asset_identity import member_coverage, pack_was_read
from za_native_trace_packs import INPUT, PRIVATE


REPORT = PRIVATE / 'runs/paldea-unified-za-hotel-actor-trace-01/child.log'
REPORT_SHA = '627e0ccbac4b5b2f9dadd2ccaf05e905d981629495d323cbc90a71ad03e35ece'
FAMILY, STEM = 'tr0008_00_friend_m', 'tr0008_00'
MODEL_FOLDER = f'ik_chara/model_uq/{FAMILY}'
LOCATOR = f'{MODEL_FOLDER}/{STEM}_loc.trskl'
MOTION = f'ik_chara/motion_uq/{FAMILY}/{STEM}_base.trmdt'
MODEL_CHOICES = (f'{MODEL_FOLDER}/{STEM}.trmdl', f'{MODEL_FOLDER}/model/{STEM}.trmdl')
MODEL_PACK = 'arc/ik_charamodel_uqtr0008_00_friend_mtr0008_00_loc.trskl.trpak'
MOTION_PACK = 'arc/ik_charamotion_uqtr0008_00_friend_mtr0008_00_base.trmdt.trpak'
PACK_EVIDENCE = {MODEL_PACK: (2331, 2_326_432, 38_985, 'stock_character_skeleton_pack'),
                 MOTION_PACK: (2330, 2_144_288, 38_984, 'stock_character_animation_pack')}
QUERIES = {'root_model': (MODEL_PACK, MODEL_CHOICES), 'locator_skeleton': (MODEL_PACK, (LOCATOR,)),
           'base_motion': (MOTION_PACK, (MOTION,))}
DESCRIPTOR_LIMIT = 16 * 1024


def accepted_attribution():
    raw, _ = bounded(REPORT, 24 * 1024)
    if sha256(raw).hexdigest() != REPORT_SHA:
        raise ValueError('Expected the exact earlier occupied-only actor attribution')
    report = json.loads(raw)
    if ((report['occupied_run'], report['quiet_run'], report['occupied_only_archive_requests'], report['pack_payloads_read'])
            != (STOCK, QUIET, 25, 0)):
        raise ValueError('The earlier occupied-only actor attribution changed')
    candidates = {row['pack']: row for row in report['actor_owner_candidates']}
    for path, pack in ((LOCATOR, MODEL_PACK), (MOTION, MOTION_PACK)):
        ordinal, size, ms, role = PACK_EVIDENCE[pack]
        row = candidates.get(pack)
        if (f"arc/{path.replace('/', '')}.trpak" != pack or row is None or len(candidates) != 8
                or (row['exclusive_read_ordinals'], row['interval_bytes'], row['first_request_ms_from_initial_storage'],
                    row['role']) != ([ordinal], size, ms, role)):
            raise ValueError('The exact selected character archive names or occupied ordinals changed')


def native_pack_evidence(archive, occupied, quiet):
    quiet_ranges = [(i, at, at + size, ms) for i, (path, at, size, ms) in enumerate(quiet, 1)
                    if path == ARCHIVE and size]
    observed = {}
    for pack, (ordinal, expected_size, ms, _) in PACK_EVIDENCE.items():
        interval = archive.packs.get(fnv(pack))
        if interval is None:
            raise ValueError('An exact named character owner disappeared from ONEPACK')
        start, size = interval
        if (size != expected_size or occupied[ordinal - 1] != (ARCHIVE, start, size, ms)
                or pack_was_read(interval, quiet_ranges)):
            raise ValueError('The exact contained occupied read or quiet absence witness changed')
        observed[pack] = (ordinal, start, start + size, ms)
    return observed


def selected_members(directory):
    return {role: [path for path in paths if directory[fnv(path)] == [owner]]
            for role, (owner, paths) in QUERIES.items()}


def descriptor_layout(archive, path, member, budget):
    width = member['decoded_size_declared']
    if not 0 < width <= DESCRIPTOR_LIMIT:
        return {'status': 'exact_model_above_descriptor_read_bound'}
    decoded, payload, error = read_member(archive, MODEL_PACK, fnv(path), DESCRIPTOR_LIMIT)
    if error or payload is None or len(payload) != width or any(decoded[key] != value for key, value in member.items()):
        return {'status': 'bounded_descriptor_decode_refused'}
    try:
        summary = inspect([('trmdl', payload)])['roots'][0]
        root = _Reader(memoryview(payload), budget).root
    except DescriptorError:
        budget.check()
        return {'status': 'decoded_bounded_model_layout_withheld', 'decoded_members': 1}
    return {'status': 'bounded_model_layout_verified', 'decoded_members': 1,
            'decoded_sha256': decoded['decoded_sha256'], 'decoded_size': width,
            'root_present_slots': [i for i, at in enumerate(root.slots) if at],
            'mesh_reference_count': summary['mesh_reference_count']}


def main():
    accepted_attribution()
    _, _, occupied = read_history(STOCK)
    _, _, quiet = read_history(QUIET)
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 14
    keys = {fnv(path) for _, paths in QUERIES.values() for path in paths}
    if len(keys) != 4:
        raise ValueError('The four exact character path candidates collide')
    matches = selected_members(archive_members(image, stamp[0], keys, budget))
    results = {}
    layout = {'status': 'no_unique_covered_root_model'}
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        observed = native_pack_evidence(archive, occupied, quiet)
        for role, candidates in matches.items():
            if len(candidates) != 1:
                results[role] = {'status': 'no_unique_owner_match', 'matching_exact_candidate_count': len(candidates)}
                continue
            path, = candidates
            owner, _ = QUERIES[role]
            key = fnv(path)
            ordinal, start, end, ms = observed[owner]
            archive.read_pack(owner, maximum_width=end - start)
            member, _ = archive.member(owner, key, decode=False)
            cover = member_coverage(archive, owner, path, [(ordinal, start, end, ms)])
            if (member is None or cover is None or member['member_hash'] != f'{key:016x}'
                    or cover['encoded_size'] != member['encoded_bytes'] or cover['baseline_reads'][0]['ordinal'] != ordinal):
                raise ValueError('The exact directory candidate lacks complete encoded coverage in its selected pack')
            results[role] = {'status': 'exact_member_with_complete_occupied_request', 'logical_path': path,
                             'owner_pack': owner, 'archive_member': member, 'encoded_coverage': cover}
            if role == 'root_model':
                layout = descriptor_layout(archive, path, member, budget)
        if set(archive.opened) - PACK_EVIDENCE.keys() or archive.total_read > sum(row[1] for row in PACK_EVIDENCE.values()):
            raise ValueError('The probe exceeded the two fixed character owner packs')
        opened, read_bytes = len(archive.opened), archive.total_read
    if source_stamp(image) != stamp:
        raise ValueError('The staged stock archive changed during the covered-member check')
    print(json.dumps({'actor_family': FAMILY, 'attribution_sha256': REPORT_SHA, 'exact_path_candidate_count': len(keys),
                      'owner_requests_present_only_in_occupied_run': True, 'members': results, 'one_model_layout': layout,
                      'owner_packs_opened': opened, 'owner_pack_bytes_inspected': read_bytes,
                      'actor_identity_motion_binding_or_native_registration_verified': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
