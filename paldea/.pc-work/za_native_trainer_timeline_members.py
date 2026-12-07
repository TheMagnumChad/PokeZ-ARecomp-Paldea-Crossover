"""Resolve the two fully requested trainer challenge timelines to exact archive members."""

from hashlib import sha256
import json
from time import monotonic

from probe_world_resources import _Budget, fnv
from violet_scene_dependencies import Archive, archive_members, literal_paths
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_field_members import EE140_PACK, receipt
from za_native_station_asset_identity import member_coverage, pack_was_read
from za_native_station_profile_diff import bounded_bytes
from za_native_trainer_challenge_trace import ARCHIVE, CHALLENGE, HOLD, historical_trace
from za_native_trace_packs import INPUT, PRIVATE


REPORT = PRIVATE / 'runs/paldea-unified-za-stock-royale-trainer-trace-01/child.log'
REPORT_SHA = '0b4f2e5708aa60f14ddf4cb8484921472b7918e80bbf75b844cf18518eea56db'
PACKS = {
    'ik_demo/ee/ee140/ee140.trtml': ('arc/ik_demoeeee140ee140.trtml.trpak', 2208, 2_776_452_608, 9536, 92_750),
    'ik_demo/ee/ee141/ee141.trtml': ('arc/ik_demoeeee141ee141.trtml.trpak', 2209, 2_423_179_536, 7952, 92_751),
}
SCENE = 'world/ik_scene/parts/demo/ee/ee140_/ee140_0.trscn'
DECODE_LIMIT = 64 * 1024


def accept_attribution(report):
    if ((report['hold_run'], report['challenge_run'], report['hostile_sight_frame'],
         report['challenge_cutscene_frame'], report['pack_payloads_read']) != (HOLD, CHALLENGE, 5250, 5320, 0)):
        raise ValueError('The stock trainer attribution identity changed')
    complete = {row['pack']: row for row in report['full_named_intervals_unique_to_challenge_trace']}
    for path, (pack, ordinal, _, width, ms) in PACKS.items():
        row = complete.get(pack)
        if (f"arc/{path.replace('/', '')}.trpak" != pack or not row
                or (row['exclusive_read_ordinals'], row['interval_bytes'], row['first_request_ms_from_initial_storage'])
                != ([ordinal], width, ms)):
            raise ValueError('Expected the exact late full interval for each named timeline')


def admitted_range(packs, challenge, held, evidence):
    pack, ordinal, start, width, ms = evidence
    if (packs.get(fnv(pack)) != (start, width) or challenge[ordinal - 1] != (ARCHIVE, start, width, ms)
            or pack_was_read((start, width), held)):
        raise ValueError('Expected the original fully covered timeline range with no gate-hold overlap')
    return ordinal, start, start + width, ms


def main():
    raw = bounded_bytes(REPORT, 16 * 1024)
    if sha256(raw).hexdigest() != REPORT_SHA:
        raise ValueError('Expected the exact prior trainer challenge attribution report')
    accept_attribution(json.loads(raw))
    _, hold = historical_trace(HOLD)
    _, challenge = historical_trace(CHALLENGE)
    held = [(i, at, at + width, ms) for i, (path, at, width, ms) in enumerate(hold, 1)
            if path == ARCHIVE and width]
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected the direct offline archive input receipt')
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 14
    expected = {**{path: evidence[0] for path, evidence in PACKS.items()}, SCENE: EE140_PACK}
    keys = {path: fnv(path) for path in expected}
    if len(set(keys.values())) != len(keys):
        raise ValueError('An exact named path key collided')
    catalogue = archive_members(image, stamp[0], keys.values(), budget)
    verified = {path: owner for path, owner in expected.items() if catalogue[keys[path]] == [owner]}
    rows = []
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        ranges = {path: admitted_range(archive.packs, challenge, held, evidence) for path, evidence in PACKS.items()}
        for path, evidence in PACKS.items():
            pack, ordinal, _, width, _ = evidence
            row = {'path_candidate': path, 'owner_pack': pack, 'challenge_read_ordinal': ordinal,
                   'directory_owner_matches': path in verified}
            rows.append(row)
            if path not in verified:
                continue
            _, _, members = archive.read_pack(pack, maximum_width=width)
            coverage = member_coverage(archive, pack, path, [ranges[path]])
            if coverage is None or keys[path] not in members:
                raise ValueError('A directory match is missing a completely covered in-pack member')
            member, payload, reason = read_member(archive, pack, keys[path], DECODE_LIMIT)
            if member is None or member['encoded_bytes'] != coverage['encoded_size']:
                raise ValueError('The exact timeline member encoded size changed')
            row.update(exact_member=member, complete_encoded_coverage=coverage, optional_decode_status=reason or 'bounded')
            if payload is not None:
                row['length_prefixed_exact_resource_links'] = sorted((literal_paths(payload, budget) & verified.keys()) - {path})
        if set(archive.opened) - set(expected[path] for path in PACKS) or archive.total_read > 17_488:
            raise ValueError('The two fixed observed timeline pack extent bounds were exceeded')
        opened, width = len(archive.opened), archive.total_read
    if stamp != source_stamp(image):
        raise ValueError('The private archive changed during the exact timeline inspection')
    print(json.dumps({'attribution_sha256': REPORT_SHA, 'trainer_challenge_visual_frame': 5320,
                      'members': rows, 'verified_ee140_scene_directory_path': SCENE if SCENE in verified else None,
                      'pack_reads': opened, 'pack_bytes_inspected': width,
                      'path_links_are_untyped': True, 'timeline_playback_order_or_lifetime_verified': False,
                      'battle_roster_transition_handler_verified': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
