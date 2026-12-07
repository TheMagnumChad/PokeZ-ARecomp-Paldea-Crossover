"""Check the exact main Academy camera owner's sibling and map member identities."""
import json
from pathlib import Path
import re
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import read_metadata
from violet_scene_academy_probe import ROOM_PREFIX, local_components, sibling_paths
from violet_scene_dependencies import Archive, DATA, MiB, _Budget, archive_members, fnv
from violet_scene_room_child_closure import ROLES
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from violet_scene_station_assets import receipt


ROOM = 'a_sch_entrance01'
OWNER = f'arc/worldscenepartsfieldroom{ROOM}{ROOM}_camera_{ROOM}_camera_0.trscn.trpak'
DECODE_ROLES = ('obj', 'event', 'area_col', 'room_parent')
OTHER_ROLES = ('scenario_common', 'npc_scenario_common', 'env')
MAP_SUFFIXES = ('.imap.trpak', '.trscn.trpak')
OWNER_LIMIT = 3
PACK_BYTES = 4 * MiB
DECODE_BYTES = MiB
WITNESS_LIMIT = 64


def candidate_paths():
    paths = {path: role for role in (*ROLES, *OTHER_ROLES)
             for path in sibling_paths(f'../{ROOM}/{ROOM}_{role}_/{ROOM}_{role}.trscn')}
    # The shared House root owner flattens `<room>_/<room>_0.trscn`.
    for stem in (f'{ROOM_PREFIX}{ROOM}_/{ROOM}', f'{ROOM_PREFIX}{ROOM}/{ROOM}', f'{ROOM_PREFIX}{ROOM}'):
        for tail in ('.trscn', '_0.trscn', '_1.trscn'):
            paths[stem + tail] = 'room_parent'
    return paths


def map_owner_name(name):
    return (ROOM in name and 'battlebg' not in name and name.endswith(MAP_SUFFIXES)
            and (name.endswith('.imap.trpak') or name.startswith('arc/worldscene')))


def map_member_paths(indexed):
    """Derive only room-token splits from actual map/parent owner spellings."""
    paths = {}
    prefixes = ('world/scene/field/area/', 'world/scene/field/map/', ROOM_PREFIX, 'world/map/')
    for name, _, _ in indexed:
        flat = name.removeprefix('arc/').removesuffix('.trpak')
        if '/' in flat and re.fullmatch(r'[a-z0-9_/]+\.(?:imap|trscn)', flat):
            paths[flat] = 'map_parent_name'
        for prefix in prefixes:
            suffix = flat.removeprefix(prefix.replace('/', ''))
            if suffix == flat:
                continue
            match = re.fullmatch(rf'{ROOM}(?:_\d{{1,2}})?\.(?:imap|trscn)', suffix)
            if match:
                paths[prefix + suffix] = 'map_parent_name'
                continue
            nested = suffix.removeprefix(ROOM + '_')
            if nested != suffix and re.fullmatch(rf'{ROOM}(?:_\d{{1,2}})?\.(?:imap|trscn)', nested):
                paths[f'{prefix}{ROOM}_/{nested}'] = 'map_parent_name'
    return paths


def prior_camera(previous):
    rows = [row for row in previous['exact_archive_probe_candidates']
            if row['owner'] == OWNER and row['room'] == ROOM and row['role'] == 'camera']
    if len(rows) != 1 or not previous['source_unchanged'] or previous['violet_version'] != '4.0.0':
        raise ValueError('violet_academy_camera_receipt_refused')
    row = rows[0]
    exact = {item['logical_path']: item for item in row['exact_paths_in_owner']}
    expected = sibling_paths(f'../{ROOM}/{ROOM}_camera_/{ROOM}_camera.trscn')[1:]
    if (set(exact) != set(expected) or row['scene']['root_objects'] != 0 or row['indexed_pack_span'] > PACK_BYTES
            or any(item['pack'] != OWNER or item['member_hash'] != f'{fnv(path):016x}'
                   or item['decoded_size_declared'] != 108 for path, item in exact.items())):
        raise ValueError('violet_academy_exact_camera_evidence_changed')
    return row, exact


def matching_members(archive, paths, owners, camera_keys, budget):
    results, opened = [], {OWNER}
    ordered = sorted(paths, key=lambda path: (DECODE_ROLES.index(paths[path]) if paths[path] in DECODE_ROLES else 99, path))
    for path in ordered:
        budget.check()
        key = fnv(path)
        matches = owners[key]
        in_camera = key in camera_keys
        if not matches and not in_camera:
            continue
        row = {'logical_path': path, 'role': paths[path], 'member_hash': f'{key:016x}', 'catalogue_owners': matches,
               'member_present_in_exact_camera_pack': in_camera}
        results.append(row)
        if len(matches) != 1 or (in_camera and matches != [OWNER]):
            row['status'] = 'no_unique_consistent_member_owner'
            continue
        owner = matches[0]
        if owner not in opened:
            own_span = archive.packs.get(fnv(owner))
            if len(opened) >= OWNER_LIMIT or own_span is None or own_span[1] > PACK_BYTES:
                row['status'] = 'unique_owner_metadata_only'
                continue
            opened.add(owner)
        try:
            entry, _ = archive.member(owner, key, decode=False)
        except (KeyError, ValueError):
            budget.check()
            row['status'] = 'catalogue_owner_pack_metadata_refused'
            continue
        if not entry or entry['member_hash'] != row['member_hash']:
            row['status'] = 'member_absent_from_catalogue_owner'
            continue
        row.update(status='exact_member_in_catalogue_owner', member=entry)
    return results


def choose_child(rows):
    usable = [row for row in rows if row['status'] == 'exact_member_in_catalogue_owner'
              and row['role'] in DECODE_ROLES and row['logical_path'].endswith('.trscn')
              and 108 < row['member']['decoded_size_declared'] <= DECODE_BYTES
              and row['member']['encoding'] in ('stored', 'oodle')]
    return min(usable, key=lambda row: (DECODE_ROLES.index(row['role']),
                                        -row['member']['decoded_size_declared'], row['logical_path']), default=None)


def main():
    prior, camera = prior_camera(receipt(DATA / 'violet-academy-entrance-probe-01.json'))
    current = receipt(DATA / 'input-receipt.json')
    if current['violet_version'] != '4.0.0' or not current['both_inputs_ready'] or not current['source_files_unchanged']:
        raise ValueError('violet_academy_current_source_refused')
    image = DATA / 'violet/extracted/v400/romfs/romfs.bin'
    before = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 16
    indexed = read_metadata(image, budget, select_packs=map_owner_name)['selected_pack_metadata']
    paths = {**map_member_paths(indexed), **candidate_paths()}
    if len(paths) > WITNESS_LIMIT:
        raise ValueError('violet_academy_owner_candidate_limit')
    owners = archive_members(image, before[0], {fnv(path) for path in paths}, budget)
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        if archive.packs[fnv(OWNER)][1] != prior['indexed_pack_span'] or any(owners[fnv(path)] != [OWNER] for path in camera):
            raise ValueError('violet_academy_camera_archive_identity_changed')
        _, _, keys = archive.read_pack(OWNER)
        rows = matching_members(archive, paths, owners, set(keys), budget)
        confirmed = {row['logical_path']: row['member'] for row in rows if row['status'] == 'exact_member_in_catalogue_owner'}
        if any(confirmed.get(path, {}).get(key) != value for path, prior_member in camera.items()
               for key, value in prior_member.items() if key != 'logical_path'):
            raise ValueError('violet_academy_camera_member_metadata_changed')
        chosen = choose_child(rows)
        child = None
        if chosen:
            path = chosen['logical_path']
            entry, payload, reason = read_member(archive, chosen['catalogue_owners'][0], fnv(path), DECODE_BYTES)
            child = {'logical_path': path, 'role': chosen['role'], 'member': entry, 'status': reason}
            if not reason:
                try:
                    child.update(scene=local_components(payload, path, budget), status='exact_scene_envelope_verified')
                except ValueError:
                    budget.check()
                    child['status'] = 'exact_member_scene_reader_refused'
    edges = sorted({path for row in (child or {}).get('scene', {}).get('component_path_witnesses', [])
                    for path in row['candidate_paths']})[:WITNESS_LIMIT]
    dependency_owners = archive_members(image, before[0], {fnv(path) for path in edges}, budget) if edges else {}
    if source_stamp(image) != before:
        raise ValueError('violet_academy_owner_source_changed')
    known_hashes = {fnv(path) for path in paths}
    result = {'room_name_witness': ROOM, 'camera_owner': OWNER, 'camera_owner_members': len(keys),
              'candidate_member_path_count': len(paths), 'camera_owner_hashes_accounted_for': len(set(keys) & known_hashes),
              'remaining_camera_hash_sample': [f'{key:016x}' for key in sorted(set(keys) - known_hashes)[:16]],
              'scoped_map_and_scene_owner_names': [row[0] for row in indexed[:24]],
              'visible_member_witnesses': rows,
              'one_decoded_candidate': child,
              'dependent_owner_witnesses': [{'path': path, 'owners': dependency_owners[fnv(path)]} for path in edges],
              'source_unchanged': True, 'native_lobby_room_verified': False, 'native_unlock_verified': False}
    with (DATA / 'violet-academy-owner-probe-02.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps({'camera_owner_members': len(keys), 'camera_owner_hashes_accounted_for': result['camera_owner_hashes_accounted_for'],
                      'exact_non_camera_members': sum(row['role'] != 'camera' and row['status'] == 'exact_member_in_catalogue_owner'
                                                      for row in rows),
                      'bounded_child_decode': child['status'] if child else None, 'native_lobby_room_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, KeyError, ValueError, TypeError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'violet_academy_owner_probe_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
