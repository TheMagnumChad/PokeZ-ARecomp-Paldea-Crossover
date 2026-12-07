"""Qualify the saved Poco marker against the retained local Violet atlas."""

from argparse import ArgumentParser
import json
from math import hypot, isfinite
from pathlib import Path

from verify_violet_academy_walk_runtime import completed_run
from za_academy_area_registry import SAVE_BYTES, SAVE_MAIN, XYZ, area_record
from za_academy_evolution_relocation import POSITION
from za_native_hotel_save_location_token import CONTROLS, launcher_contract
from za_native_hotel_saved_pose_compare import location_key, sealed_mains
import za_poco_gare_arrival as poco
import za_poco_independent_scene as scene
import violet_paldea_atlas_world_fit as atlas
import violet_poco_lighthouse_ground_preflight as lighthouse


ATLAS_SOURCE = '33c242ed3f1512088c1158ca5b68157eaae4d3042890b4a3bfe0510b68fc8527'
ATLAS_FIT_SOURCE = '0b439d67b27d7b76a5272215c4f4441e5d53ea296d04bd41e0eba62cc2d7dcb9'
ATLAS_FEATURES = 'a66b64de71cfb1efffbad9d49d5c59249267f7fb0dca056f669afad601fd0a5f'
ATLAS_SCALE = 0.6001752
MAX_SUPPORT_XZ = 0.002
EXPECTED_ATLAS_SEPARATION = 17.2248
ATLAS_SEPARATION_TOLERANCE = 0.005
MAP_CONTROL = 'fa2b9977146284382e6797194e3f7c2fd40e9543d0ac61761baa5199515cc731'


def identity_support(receipt):
    support = receipt['poco_terrain_scene']
    collider, = (row for row in support['files'] if row['logical_path'] == scene.COLLIDER)
    poco.require(support['area'] == scene.AREA and support['identity_coordinate_frame'] is True
                 and support['source_patch_receipt_sha256'] == scene.PATCH_REPORT_SHA
                 and (collider['expected_bytes'], collider['mounted_sha256'], collider['complete_native_read_range'])
                 == (scene.COLLIDER_BYTES, scene.COLLIDER_SHA, True), 'The admitted identity-placed Violet support changed.')


def saved_positions():
    poco.admitted_arrival()
    poco.admitted_continue()
    map_run = lighthouse.MAP_RUN
    control, digest = poco.load_control(poco.WORK / f'unified-za-{map_run}.json')
    poco.require(digest == MAP_CONTROL and control['input'] == '900:A:10,3600:PLUS:10'
                 and control['qa_save_seed'] == poco.RUN, 'The retained Poco map control changed.')
    completed_run(poco.QA / map_run, f'paldea-unified-za-{map_run}', control['capture_frames'])
    map_receipt = poco.sealed(poco.QA / map_run / 'receipt.json', lighthouse.MAP_SHA)
    contact = poco.sealed(poco.QA / poco.CONTACT_RUN / 'receipt.json', poco.CONTACT_RECEIPT)
    poco.require(map_receipt['profile_identity']['seed_main_sha256']
                 == map_receipt['poco_terrain_reload']['fresh_resume_main_sha256'] == poco.ARRIVAL_MAIN_SHA
                 and contact['poco_terrain_contact']['poco_contact_verified'] is True
                 and contact['poco_terrain_scene']['exact_numbered_scene_and_collider_runtime_digests'] is True,
                 'Expected the exact native map seed and verified support contact.')
    for receipt in map_receipt, contact:
        identity_support(receipt)

    contract = launcher_contract()  # Pinned authored parser. No original guest executable needed.
    controls = ((poco.QA / row[0] / SAVE_MAIN, row[-1]) for row in CONTROLS)
    key = location_key(tuple(sealed_mains(controls, expected_size=SAVE_BYTES)), contract)
    sealed = ((poco.QA / run / SAVE_MAIN, digest) for run, digest in (
        (poco.RUN, poco.ARRIVAL_MAIN_SHA), (poco.OUTDOOR_FIELD_TRAVEL_RELOAD, poco.ARRIVAL_MAIN_SHA),
        (map_run, poco.ARRIVAL_MAIN_SHA), (poco.CONTACT_RUN, poco.CONTACT_MAIN)))
    arrived, resumed, mapped, supported = sealed_mains(sealed, expected_size=SAVE_BYTES)
    poco.require(arrived == resumed == mapped, 'The three independent native Poco main copies changed.')
    positions = []
    for raw in arrived, supported:
        _, record = area_record(raw, key, contract)
        poco.require(record[slice(*poco.AREA_FIELD)] == poco.AREA_BYTES, 'Expected the exact saved Poco area.')
        positions.append(XYZ.unpack_from(record, POSITION[0]))
    return positions


def calibration():
    for module, digest in ((atlas, ATLAS_SOURCE), (atlas.atlas_fit, ATLAS_FIT_SOURCE)):
        lighthouse.TRACE.sealed(Path(module.__file__).resolve(), 64 << 10, digest)
    fit = atlas.check()
    poco.require((fit['status'], fit['signature_sha256'], fit['atlas_texels_per_world_unit'])
                 == ('qualified_local_world_to_atlas', ATLAS_FEATURES, ATLAS_SCALE)
                 and fit['lighthouse_pose_receipt_sha256'] == lighthouse.SAMPLE_SHA
                 and fit['held_pose_error_feature_px'] <= 0.5 and fit['reflected_held_pose_error_feature_px'] >= 9.,
                 'The retained local atlas calibration no longer qualifies.')
    return fit


def compare(saved, support, original, scale):
    poco.require(all(isfinite(value) for row in (saved, support, original) for value in row) and scale == ATLAS_SCALE,
                 'Expected finite positions and the sealed local atlas scale.')
    sx, sy, sz = saved
    contact_error = hypot(sx - support[0], sz - support[2])
    separation = hypot(sx - original[0], sz - original[2])
    atlas_separation = scale * separation
    poco.require(contact_error <= MAX_SUPPORT_XZ, 'The saved marker left the measured Violet support tolerance.')
    poco.require(abs(atlas_separation - EXPECTED_ATLAS_SEPARATION) <= ATLAS_SEPARATION_TOLERANCE,
                 'Expected the independently distinct Lighthouse landing and calibrated local separation.')
    return {'support_checkpoint_xz_difference': round(contact_error, 5),
            'original_lighthouse_horizontal_difference': round(separation, 5),
            'original_lighthouse_absolute_height_difference': round(abs(sy - original[1]), 5),
            'original_lighthouse_local_atlas_distance_texels': round(atlas_separation, 4)}


def check():
    saved, support = saved_positions()
    fit = calibration()
    return {'kind': 'za_poco_local_saved_position_to_violet_atlas',
            'scope': 'identity_placed_p1_poco_fixture_and_local_violet_atlas_fit',
            'native_save_receipt_sha256': poco.ARRIVAL_RECEIPT_SHA,
            'native_continue_receipt_sha256': poco.CONTINUE_RECEIPT_SHA,
            'native_map_receipt_sha256': lighthouse.MAP_SHA,
            'support_contact_receipt_sha256': poco.CONTACT_RECEIPT,
            'lighthouse_pose_receipt_sha256': lighthouse.SAMPLE_SHA,
            'atlas_signature_sha256': fit['signature_sha256'],
            'atlas_texels_per_world_unit': fit['atlas_texels_per_world_unit'],
            'independent_save_continue_map_copies_match': True,
            'live_movement_verified': False, 'displayed_native_map_marker_verified': False,
            'paldea_wide_alignment_verified': False,
            **compare(saved, support, lighthouse.admitted_position(), fit['atlas_texels_per_world_unit'])}


def self_test():
    origin = (0., 0., 0.)
    saved = (28.7, .34, 0.)
    assert compare(saved, (28.7, .34, .001), origin, ATLAS_SCALE)['support_checkpoint_xz_difference'] == .001
    for support, lighthouse_pose in (((28.7, .34, .003), origin), (saved, saved)):
        try:
            compare(saved, support, lighthouse_pose, ATLAS_SCALE)
        except ValueError:
            continue
        raise AssertionError('An unsupported saved marker or identical Lighthouse pose was admitted.')
    print('Local saved marker support and separation guards passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(check(), allow_nan=False), flush=True)
