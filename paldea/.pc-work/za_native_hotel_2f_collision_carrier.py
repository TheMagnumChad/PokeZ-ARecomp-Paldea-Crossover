"""Stage and verify the exact two-file 2F courtyard collider delivery diagnostic."""

from argparse import ArgumentParser
from hashlib import sha256
import json

from verify_violet_academy_walk_runtime import completed_run, read_json, scoped_readback
from violet_courtyard_block5_native import prepared as prepared_collider
from violet_scene_bedroom_additive_collision import HOST, publish_stage, redirect_collision, source_scenes
from violet_scene_bedroom_three_parts import give_s0_distinct_name
from violet_scene_enrollment_attribution import bounded
from violet_scene_stage import source_stamp
from violet_scene_station_assets import LAYER, checked_payloads, receipt, write_files
from za_native_hotel_2f_collision_append import (
    ALIAS, AREA, BLOCK, BLOCK_SHA, DOOR_COLLISION_PATHS, DOOR_ROLE_SHA, HOST_CHILD_SHA, HOST_RUN, HOUSE_OBJECT_SHA, NAMES,
    PATH, append_collision, checked_door_colliders, checked_host, matches_saved_roles, require,
)
from za_native_hotel_elevator_2f_saved_token import RETURN_CONTROL_SHA, RETURN_SAVE, RUN as SEED, SOURCE_2F_MAIN_SHA
from za_native_hotel_saved_pose_compare import SAVE_SIZE, released_report
from za_native_scene_delivery import QA, ingredient
from za_native_station_profile_diff import MAX_FRAME_BYTES, WORK, load_control


NAME = 'court-2f-01'
RUN = 'hotel-2f-courtyard-carrier-01'
RETURN_RUN = 'court-2f-return-01'
KIND = 'za_hotel_2f_courtyard_carrier'
APPEND_JOB = 'paldea-unified-za-hotel-2f-collision-append-03'
APPEND_SHA = '42eeab6cdc8a9560c2479ab66c4b9708a3ab8f6922e0e49bf6871b98b758f5f4'
SCENE_SHA = '24bc4f1f2b0e0c478a4c7e662f0e66c26ff42062e149e2b56cc9df3b5d669650'
STOCK_CONTROL_SHA = '4a1eac3f0950e313557e92f6a6d3f871f77aa0b62e454dc0c70d23edbbb29d6b'
SNAPSHOT = 830
FILES = [{'logical_path': path, 'relative_file': (LAYER / path).as_posix(), 'size': size, 'sha256': digest}
         for path, size, digest in ((PATH, 17740, SCENE_SHA), (ALIAS, 6588, BLOCK_SHA))]


def check_windows_paths(root, run=RUN):
    temporary = root.with_name(f'.{root.name}-00000000')
    require(all(len(str(parent / file['relative_file'])) < 260
                for parent in (root, temporary, QA / run / 'data') for file in FILES),
            'The private 2F stage or mount exceeds the Windows path limit')


def check_control(run=RUN):
    require(run in (RUN, RETURN_RUN), 'Unexpected private 2F control')
    if run == RETURN_RUN:
        stock, digest = load_control(WORK / f'unified-za-{RETURN_SAVE}.json')
        require(digest == RETURN_CONTROL_SHA, 'The reviewed normal 2F to 1F Save control changed')
    else:
        stock, digest = load_control(WORK / f'unified-za-{HOST_RUN}.json')
        require(digest == STOCK_CONTROL_SHA and stock.pop('scene_identity_ingredient') == HOST_RUN
                and stock['capture_frames'] == [4510, 5030], 'The exact marked-012 approach changed')
    trial, _ = load_control(WORK / f'unified-za-{run}.json')
    require(stock['qa_save_seed'] == SEED
            and trial == stock | {'label': run, 'violet_courtyard_additive_ingredient': NAME, 'fs_read_ordinal': SNAPSHOT},
            'Expected the exact stock actions and same private 2F checkpoint')
    return trial


def exact_manifest():
    evidence = released_report(APPEND_JOB, APPEND_SHA)
    proof = evidence['composition']
    require((evidence['status'], evidence['native_area'], evidence['validated_loose_scene_child'],
             evidence['validated_loose_scene_sha256'], evidence['collider_alias'], evidence['collider_sha256'],
             evidence['new_collision_node_path'], evidence['sealed_door_collision_role_sha256']) ==
            ('one_typed_2f_append_candidate', AREA, PATH, HOST_CHILD_SHA, ALIAS, BLOCK_SHA, [5, 0], DOOR_ROLE_SHA)
            and (proof['composed_size'], proof['composed_sha256']) == (FILES[0]['size'], SCENE_SHA)
            and proof['original_native_block_roundtrip_verified'] is True
            and tuple(tuple(path) for path in proof['preserved_existing_collision_paths']) == DOOR_COLLISION_PATHS
            and evidence['bytes_staged'] == evidence['archive_payloads_opened'] == 0
            and evidence['native_2f_collision_component_instantiated'] is False,
            'Expected the released exact two-part 2F preflight')
    return {'kind': KIND, 'ingredient': NAME, 'append_preflight_sha256': APPEND_SHA,
            'host_stamp': list(source_stamp(HOST)), 'files': FILES, 'composition': proof,
            'arrival_or_contact_verified': False}


def stage():
    root = ingredient(NAME)
    require(not root.exists(), 'Expected a fresh private 2F ingredient')
    check_windows_paths(root)
    manifest = exact_manifest()
    native, roles, observed, budget = checked_host()
    existing = checked_door_colliders(native, roles, budget, observed)
    _, source = source_scenes(budget)
    donor, original = redirect_collision(source, budget, alias=ALIAS)
    require(sha256(original).hexdigest() == HOUSE_OBJECT_SHA, 'The exact donor object changed')
    donor = give_s0_distinct_name(donor, budget, replacement=NAMES[BLOCK])
    scene, proof = append_collision(native, donor, budget, name=NAMES[BLOCK], alias=ALIAS, allowed_existing=existing)
    _, collider = prepared_collider('courtyard-b5-127')
    payloads = (scene, collider)
    require(matches_saved_roles(proof, manifest['composition'])
            and all((len(raw), sha256(raw).hexdigest()) == (row['size'], row['sha256'])
                    for raw, row in zip(payloads, FILES, strict=True)), 'The exact composed 2F or collider bytes changed')
    publish_stage(root, manifest, payloads, tuple(manifest['host_stamp']), readback=True)
    print(json.dumps(manifest, allow_nan=False), flush=True)


def checked_mount():
    root = ingredient(NAME)
    require(receipt(root / 'receipt.json') == exact_manifest(), 'Expected the exact private two-file 2F stage')
    return checked_payloads(root, FILES, LAYER)


def unchanged_main(qa):
    data, _ = bounded(qa / 'save/save_0/main', SAVE_SIZE)
    require(len(data) == SAVE_SIZE and sha256(data).hexdigest() == SOURCE_2F_MAIN_SHA,
            'The exact private 2F main changed')


def mount_carrier(data):
    run = data.parent.name
    require(run in (RUN, RETURN_RUN) and data == QA / run / 'data' and data.resolve(strict=True) == data
            and not (data / 'mods').exists(),
            'Expected the exact fresh private 2F QA directory')
    check_windows_paths(QA / '_ingredients' / NAME, run)
    check_control(run)
    unchanged_main(data.parent)
    write_files(data, checked_mount())


def complete_pair(rows):
    require(len(rows) == len(FILES) and all(
        (event['logical_path'], event['expected_bytes'], event['mounted_sha256'], event['native_contiguous_read_bytes'])
        == (file['logical_path'], file['size'], file['sha256'], file['size']) and event['complete_native_read_range'] is True
        for event, file in zip(rows, FILES, strict=True))
        and 0 < rows[0]['first_read']['ordinal'] < rows[1]['first_read']['ordinal'],
        'Expected two complete exact native ranges with scene before collider')
    return all(event['matching_runtime_digest_bytes'] == file['size'] for event, file in zip(rows, FILES, strict=True))


def verify():
    control = check_control()
    run = QA / RUN
    completed_run(run, f'paldea-unified-za-{RUN}', control['capture_frames'])
    native = read_json(run / 'receipt.json')
    require(native['explicit_private_desktop_requested'] is True and native['global_input_or_desktop_switch'] is False,
            'Expected the isolated native 2F QA run')
    mods = run / 'data/mods'
    require({file.relative_to(run / 'data').as_posix() for file in mods.rglob('*') if file.is_file()}
            == {row['relative_file'] for row in FILES}, 'An unintended loose overlay was present')
    checked_mount()
    unchanged_main(QA / SEED)
    unchanged_main(run)
    readback = scoped_readback(run, FILES)
    digest_pair = complete_pair(readback['files'])
    frames = {frame: [sha256(bounded(qa / f'data/build/frames/frame_{frame:05}.png', MAX_FRAME_BYTES)[0]).hexdigest()
                      for qa in (QA / HOST_RUN, run)] for frame in control['capture_frames']}
    print(json.dumps({'two_full_native_ranges_verified': True, 'both_full_runtime_digests_verified': digest_pair,
                      'snapshot_ordinal': SNAPSHOT, 'readback': readback, 'private_seed_unchanged': True,
                      'marked_012_then_carrier_frame_sha256': frames, 'door_and_menu_visual_comparison_pending': True,
                      'arrival_or_contact_verified': False}, allow_nan=False), flush=True)


def self_test():
    check_control()
    check_windows_paths(QA / '_ingredients' / NAME)
    check_control(RETURN_RUN)
    check_windows_paths(QA / '_ingredients' / NAME, RETURN_RUN)
    try:
        check_windows_paths(QA / '_ingredients' / 'violet-courtyard-2f-carrier-01')
    except ValueError as error:
        assert str(error) == 'The private 2F stage or mount exceeds the Windows path limit'
    else:
        raise AssertionError('The rejected long ingredient path passed')
    rows = [{'logical_path': row['logical_path'], 'expected_bytes': row['size'], 'mounted_sha256': row['sha256'],
             'native_contiguous_read_bytes': row['size'], 'complete_native_read_range': True,
             'matching_runtime_digest_bytes': row['size'], 'first_read': {'ordinal': 810 + index}}
            for index, row in enumerate(FILES)]
    assert complete_pair(rows)
    rows[1]['matching_runtime_digest_bytes'] = 0
    assert complete_pair(rows) is False
    rows[1]['native_contiguous_read_bytes'] -= 1
    try:
        complete_pair(rows)
    except ValueError as error:
        assert str(error) == 'Expected two complete exact native ranges with scene before collider'
    else:
        raise AssertionError('A partial collider range passed')
    print('Two-file control, Windows path budget, complete-range gate and independent digest scope passed', flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'verify', 'self-test'))
    {'stage': stage, 'verify': verify, 'self-test': self_test}[parser.parse_args().mode]()
