"""Stage matched imported support and gap payloads for the same private Academy 2F Continue."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from story_avatar_uniform_trace import pinned
from verify_violet_academy_walk_runtime import completed_run, read_json, scoped_readback
from violet_courtyard_block5_sweep_stage import (
    GATE_BUILDING_SHA, PREFLIGHT_SHA, PRIVATE, RELOCATION_AUDIT_SHA, data_range, encode_translation, prepared,
    readback, sealed_json, verify_rigid_translation,
)
from violet_scene_academy_2f import ALIAS as MODEL, FILE_COUNT, NAME as VIEW_NAME, PATH as SCENE, admitted, copy_visual_layer
from violet_scene_bedroom_additive_collision import HOST, metadata
from violet_scene_enrollment_attribution import bounded
from violet_scene_stage import source_stamp
from violet_scene_station_assets import LAYER, checked_payloads, receipt, write_files
from za_native_hotel_2f_collider_catalogue import collider_sibling
from za_native_hotel_2f_collision_carrier import unchanged_main
from za_native_hotel_2f_donor_coverage import ALIGNMENT_SHA, CANDIDATE_SHA, placement, require
from za_native_hotel_2f_model_descriptor import MODEL as STOCK_MODEL
from za_native_hotel_elevator_2f_saved_token import RUN as SEED, SOURCE_2F_MAIN_SHA
from za_native_hotel_saved_pose_compare import SAVE_SIZE, released_report
from za_native_scene_delivery import QA, fnv_words, ingredient
from za_native_station_profile_diff import MAX_FRAME_BYTES, WORK, load_control


NAME = 'ac2f-floor-01'
RUNS = {'support': 'ac2f-support-01', 'gap': 'ac2f-gap-02'}
KIND = 'private_academy_2f_matched_donor_contact'
CANONICAL = collider_sibling(STOCK_MODEL)
SIZE, SNAPSHOT = 6588, 830
FRAMES = [1940, 2180, 2900, 3450]
STOP = 3510
VIEW_RECEIPT_SHA = '4e8336be5efb59d088020d19bf1eb3be2bd93c9a0941ce26ceb3d6f7d01f07c4'
VIEW_READBACK_JOB = 'paldea-unified-violet-acad-2f-readback-01'
VIEW_READBACK_SHA = '589905e9a91c60013a31430b5b600900ff4417c15b071036aa7e29177bf35d22'
RENDER_INVENTORY_SHA = '2d1d99e47f91a4d557d1bcec30aa9667292721d2b7eeaf36e69ff3156f222f59'
EXPECTED = {
    'support': ('9703306e72f199a1d9ea07538679b102e37304b193bb7ea46db3a585860b7282', '4f24e4f4cc39ce86'),
    'gap': ('df3149c1967a6fe2841bbafc907c2ce79358b8293b2ad834903564190d4df2a3', '161473d22d719c42'),
}


def control(arm):
    run = RUNS[arm]
    observed, _ = load_control(WORK / f'unified-za-{run}.json')
    require(observed == {'label': run, 'stop_frame': STOP, 'capture_frames': FRAMES, 'input': '900:A:10',
                         'trace_reads': True, 'qa_save_seed': SEED, 'fs_read_ordinal': SNAPSHOT,
                         'violet_courtyard_additive_ingredient': NAME}, 'Expected the exact stationary contact replay')
    return observed


def checked_visual_receipt():
    source = pinned(ingredient(VIEW_NAME) / 'receipt.json', VIEW_RECEIPT_SHA)
    delivered = released_report(VIEW_READBACK_JOB, VIEW_READBACK_SHA)
    scene, model = delivered['native_2f_scene_and_model_complete_reads']
    require(source['rebased_renderer_inventory_sha256'] == RENDER_INVENTORY_SHA
            and source['renderer_files'] == delivered['renderer_full_ranges'] == delivered['renderer_files'] == FILE_COUNT
            and source['imported_collision_files'] == 0 and [scene['logical_path'], model['logical_path']] == [SCENE, MODEL]
            and source['files'][0]['sha256'] == scene['mounted_sha256'] and delivered['private_save_unchanged'] is True,
            'Expected the exact independently verified shared Academy visual layer')
    return source


def prepare():
    offset, witness = placement()
    runs = PRIVATE / 'runs'
    layout = sealed_json(runs / 'paldea-violet-courtyard-block5-count127-01/child.log', PREFLIGHT_SHA)['gate_storage']
    audit = sealed_json(runs / 'paldea-unified-native-collision-relocation-audit-01/child.log', RELOCATION_AUDIT_SHA)
    gate = audit['stock_templates']['gate_building_128']
    require(gate['sha256'] == GATE_BUILDING_SHA, 'The exact donor writer template changed')
    keys = ('type_slot', 'type_name', 'data_offset', 'count', 'flag_byte')
    rows = [{key: row[key] for key in keys} for row in gate['typed_item_records']]
    _, reference = prepared('courtyard-b5-128')
    _, original = prepared('courtyard-b5-127')
    _, _, _, full_world, _, full_faces, full_proof = readback(reference, rows, 128)
    _, _, _, old_world, _, old_faces, old_proof = readback(original, rows, 127)
    require(full_world == old_world and full_proof['used_vertices'] == 94 and old_proof['used_vertices'] == 93
            and len(old_faces) == 127 and old_faces[:126] == full_faces[:126]
            and sha256(original).hexdigest() == CANDIDATE_SHA, 'The sealed donor pair changed')
    moved = encode_translation(reference, original, rows, full_world[:94], list(full_faces), list(old_faces), offset, layout)
    _, _, _, new_world, _, new_faces, new_proof = readback(moved, rows, 127)
    verify_rigid_translation(old_world, new_world, old_faces, new_faces, old_proof, new_proof, offset)
    begin, end = data_range(original)
    require(len(moved) == len(original) == SIZE and moved != original and moved[:begin + 176] == original[:begin + 176]
            and moved[end:] == original[end:], 'The translation changed the Havok envelope or retained metadata')
    return {'support': moved, 'gap': original}, witness


def collider_markers(payload):
    row = metadata(CANONICAL, payload)
    return row | {'runtime_word_fnv': fnv_words(payload)}


def identity():
    return {'kind': KIND, 'ingredient': NAME, 'host_stamp': list(source_stamp(HOST)),
            'visual_receipt_sha256': VIEW_RECEIPT_SHA, 'visual_inventory_sha256': RENDER_INVENTORY_SHA,
            'alignment_receipt_sha256': ALIGNMENT_SHA, 'staging_is_diagnostic_room_transform': True}


def stage():
    root = ingredient(NAME)
    require(not root.exists(), 'Expected a fresh private donor-contact ingredient')
    checked_visual_receipt()
    for arm in RUNS:
        control(arm)
    payloads, witness = prepare()
    arms = {arm: collider_markers(data) for arm, data in payloads.items()}
    require({arm: (row['sha256'], row['runtime_word_fnv']) for arm, row in arms.items()} == EXPECTED,
            'The exact positive or negative bytes changed since preflight')
    manifest = identity() | {'arms': arms, 'coverage': witness}
    with TemporaryDirectory(dir=root.parent, prefix='.a2f-') as directory:
        temp = Path(directory)
        require(temp.parent == root.parent and temp.resolve(strict=True) == temp,
                'Expected a direct private donor-contact stage directory')
        for arm, row in arms.items():
            destination = temp / arm
            require(len(str(destination / row['relative_file'])) < 260, 'The private collider stage path is too long')
            write_files(destination, [(row, payloads[arm])])
            checked_payloads(destination, [row], LAYER)
        with (temp / 'receipt.json').open('x', encoding='utf-8') as stream:
            json.dump(manifest, stream, allow_nan=False)
        require(list(source_stamp(HOST)) == manifest['host_stamp'], 'Stock ROMFS changed during private stage publication')
        temp.rename(root)
    print(json.dumps(manifest, allow_nan=False), flush=True)


def checked_donor(arm):
    root = ingredient(NAME)
    manifest = receipt(root / 'receipt.json')
    row = manifest['arms'][arm]
    require(all(manifest[key] == value for key, value in identity().items()) and set(manifest['arms']) == set(RUNS)
            and (row['logical_path'], row['size'], row['sha256'], row['runtime_word_fnv']) == (CANONICAL, SIZE, *EXPECTED[arm])
            and manifest['coverage']['translated_face_covers_both_with_clearance'] is True
            and manifest['coverage']['unshifted_whole_block_disjoint_from_both_footprints'] is True,
            'The exact private donor stage manifest changed')
    (file, payload), = checked_payloads(root / arm, [row], LAYER)
    require(file == collider_markers(payload), 'The exact staged collider or expected runtime word hash changed')
    return row, payload


def mount(name, data):
    run = data.parent.name
    arm, = [arm for arm, label in RUNS.items() if run == label]
    require(name == NAME and data == QA / run / 'data' and data.resolve(strict=True) == data and not (data / 'mods').exists(),
            'Expected the exact fresh private contact data directory')
    control(arm)
    unchanged_main(data.parent)
    preview = checked_visual_receipt()
    row, payload = checked_donor(arm)
    require(all(len(str(data / file['relative_file'])) < 260 for file in (*preview['files'], row)),
            'The exact donor contact mount path is too long')
    copy_visual_layer(data)
    write_files(data, [(row, payload)])


def marker_readback(log, expected):
    lines = re.findall(r'^\[fs\] +' + re.escape(CANONICAL) + rf' \+0 {SIZE:x} ([0-9a-f]{{16}})$', log, re.M)
    require(lines == [expected], 'Expected exactly one direct full native collider FNV marker')


def verify():
    checked_visual_receipt()
    unchanged_main(QA / SEED)
    _, scene_files, _, renderer = admitted()
    by_alias = {row['logical_path']: row for _, row in renderer}
    full_visual = [*scene_files, *by_alias.values()]
    result = {}
    for arm, run_name in RUNS.items():
        run = QA / run_name
        completed_run(run, f'paldea-unified-za-{run_name}', control(arm)['capture_frames'])
        native = read_json(run / 'receipt.json')
        require(native['explicit_private_desktop_requested'] is True and native['global_input_or_desktop_switch'] is False,
                'Expected isolated private replay')
        saved, _ = bounded(run / 'save/save_0/main', SAVE_SIZE)
        same_trial_main = len(saved) == SAVE_SIZE and sha256(saved).hexdigest() == SOURCE_2F_MAIN_SHA
        row, _ = checked_donor(arm)
        actual = {file.relative_to(run / 'data').as_posix() for file in (run / 'data/mods').rglob('*') if file.is_file()}
        require(actual == {file['relative_file'] for file in (*full_visual, row)}, 'The contact arm included an unexpected override')
        delivery = scoped_readback(run, [*scene_files, by_alias[MODEL], row])
        donor = delivery['files'][-1]
        require(delivery['all_focused_full_native_ranges'] is True and donor['matching_runtime_digest_bytes'] == SIZE,
                'Expected complete exact direct replacement read and both visible roots')
        log, _ = bounded(run / 'game.log', 16 << 20)
        marker_readback(log.decode('utf-8', errors='replace'), row['runtime_word_fnv'])
        frames = {frame: sha256(bounded(run / f'data/build/frames/frame_{frame:05}.png', MAX_FRAME_BYTES)[0]).hexdigest()
                  for frame in FRAMES}
        result[arm] = {'run': run_name, 'native_reads': delivery, 'exact_donor_word_fnv': row['runtime_word_fnv'],
                       'frame_sha256': frames, 'end_trial_private_main_matches_seed': same_trial_main}
    print(json.dumps({'arms': result, 'only_collision_payload_differs': True, 'private_seed_preserved': True,
                      'contact_visual_review_pending': True, 'paldea_registration_verified': False}, allow_nan=False), flush=True)


def self_test():
    for arm in RUNS:
        control(arm)
    marker = '0123456789abcdef'
    line = f'[fs]   {CANONICAL} +0 {SIZE:x} {marker}\n'
    marker_readback(line, marker)
    for invalid in (line.replace(f'{SIZE:x}', f'{SIZE - 4:x}'), line + line, line.replace(marker, 'ffffffffffffffff')):
        try:
            marker_readback(invalid, marker)
        except ValueError:
            continue
        raise AssertionError('A short, duplicate or mismatched donor read passed')
    print('Matched fixed inputs and exact direct FNV marker checks passed', flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'verify', 'self-test'))
    {'stage': stage, 'verify': verify, 'self-test': self_test}[parser.parse_args().mode]()
