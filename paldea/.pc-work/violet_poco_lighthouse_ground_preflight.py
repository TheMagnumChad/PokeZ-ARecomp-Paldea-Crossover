"""Read the sealed Lighthouse landing against the old floor and one original height grid."""

from time import monotonic

START = monotonic()

from argparse import ArgumentParser
import json
from math import hypot
from struct import pack

import run_violet_poco_lighthouse_landing_sample as landing
import violet_poco_heightmap_patch as patch
import za_poco_independent_scene as scene
from violet_scene_station_assets import LAYER
from za_poco_gare_arrival import MAX_SUPPORT_ERROR


TRACE = landing.TRACE
SAMPLE = 'paldea-violet-poco-lighthouse-landing-sample-01'
PROFILE_SHA = '8caf3cb7121b9c5a82d5fed63674a5727133d1a3b8c2fadadd31e72bba5ec4b8'
SAMPLE_SHA = '23404fbab756916d46f15893130e37e4f4ef9bbfe0af00a8f5d23873621db328'
LOG_SHA = 'b00ae22f86c559b812061a93b54cf350c8b9e37e6d7f0bc1303c3d70b7611410'
FRAME_SHA = 'f6364a4fee36e1bf1aeb37721baf10756ac0477e737fb34601a65ca8150eacfe'
CONTACT_SHA = 'd7a9c33fa6e5b89ffd668d2e184c93188a206a539ce7fe61f3a04f0475187345'
MAP_RUN = 'poco-map-open-late-01'
MAP_SHA = 'cee4706fb663fa0418217cd9dae1f7889728979c6d4fea9ca690692c79c1c7a3'


def admitted_position():
    root = landing.BASE.PRIVATE
    out = root / landing.RUN
    profile = json.loads(TRACE.sealed(root / 'runs' / SAMPLE / 'profile.json', 16 << 10, PROFILE_SHA))
    pins = landing.BASE.json_input(landing.ADMISSION)
    landing.check_pins(pins)
    receipt = json.loads(TRACE.sealed(out / 'receipt.json', 64 << 10, SAMPLE_SHA))
    observer = landing.mesagoza.observer_source()
    require = patch.require
    require((profile['label'], profile['status'], profile['exit_code'], profile['all_children_exited'],
             profile['lease_released']) == (SAMPLE, 'passed', 0, True, True)
            and (receipt['kind'], receipt['checkpoint_receipt_sha256'], receipt['exact_source_main_sha256'],
                 receipt['frame_sha256'], receipt['game_log_sha256'])
            == ('violet_poco_lighthouse_landing_native_field_pose', pins['receipt_sha256'], pins['main_sha256'], FRAME_SHA, LOG_SHA)
            and all(receipt[key] is True for key in ('exact_poco_lighthouse_landing_seed', 'scripted_continue_only',
                'ordered_stable_pose_cohorts', 'observer_hooks_restored', 'coordinates_retained_only_in_private_game_log',
                'private_source_preserved')), 'Expected the exact released original landing observation')
    require(TRACE.sealed(out / 'field-sample.lua', 16 << 10, receipt['observer_sha256']) == observer
            and landing.BASE.bounded(out / 'input.txt', 64)[0] == landing.BASE.CONTINUE,
            'Expected the exact original active field owner observer and A-only Continue')
    log = TRACE.sealed(out / 'game.log', 16 << 20, LOG_SHA).decode('utf-8', errors='replace')
    restored = [line for line in log.splitlines() if line.startswith('PALDEA_POCO_FIELD detached')]
    require(bool(restored) and set(restored) == {landing.mesagoza.RESTORED}, 'Expected explicit observer restoration')
    log = log.replace(landing.mesagoza.RESTORED, landing.mesagoza.DETACH)
    require(TRACE.trace_receipt(log)['field_pose_brackets'] == receipt['field_pose_brackets'],
            'The exact two original field pose brackets changed')
    _, _, cohorts = TRACE.pose_markers(log.splitlines())
    first, second = (rows[0][2] for rows in cohorts)
    require(pack('<3d', *first) == pack('<3d', *second), 'Expected identical original player position samples')
    return first


def current_floor():
    at = scene.QA / MAP_RUN
    contacts = json.loads(TRACE.sealed(scene.QA / scene.RUN / 'receipt.json', 64 << 10, CONTACT_SHA))
    opened_map = json.loads(TRACE.sealed(at / 'receipt.json', 64 << 10, MAP_SHA))
    for receipt in (contacts, opened_map):
        scope = receipt['poco_terrain_scene']
        row, = (entry for entry in scope['files'] if entry['logical_path'] == scene.COLLIDER)
        patch.require(scope['area'] == scene.AREA and scope['identity_coordinate_frame'] is True
                      and scope['source_patch_receipt_sha256'] == scene.PATCH_REPORT_SHA
                      and (row['expected_bytes'], row['mounted_sha256'], row['complete_native_read_range'])
                      == (scene.COLLIDER_BYTES, scene.COLLIDER_SHA, True), 'The admitted local identity floor changed')
    patch.require(contacts['poco_terrain_scene']['exact_numbered_scene_and_collider_runtime_digests'] is True
                  and contacts['poco_terrain_contact']['poco_contact_verified'] is True, 'Expected verified native floor contact')
    payload = TRACE.sealed(at / 'data' / LAYER / scene.COLLIDER, scene.COLLIDER_BYTES, scene.COLLIDER_SHA)
    template, items = scene.load_typed_building()
    vertices, faces = scene.world_grid_records(payload, items, scene.building_counts(template, items))
    patch.require(len(faces) == 128 and {i for face in faces for i in face} == set(range(81)),
                  'The mounted collision shape changed')
    return scene.MountedTerrain((), (), tuple(vertices[:81]), tuple(faces))


def classify_floor(mesh, position):
    x, y, z = position
    bounds = [(min(v[axis] for v in mesh.vertices) / scene.GRID, max(v[axis] for v in mesh.vertices) / scene.GRID)
              for axis in (0, 2)]
    distance = hypot(*(max(lo - c, c - hi, 0.) for c, (lo, hi) in zip((x, z), bounds, strict=True)))
    if distance > 0:
        try:
            scene.support_height(mesh, x, z)
        except ValueError as error:
            if str(error) == 'poco_support_no_unique_encoded_surface_at_position':
                return {'status': 'outside_encoded_floor', 'minimum_horizontal_clearance': round(distance, 3)}
            raise
        raise ValueError('Encoded floor supported a point outside its vertex envelope')
    error = abs(y - scene.support_height(mesh, x, z))
    return {'status': 'encoded_floor_contact_candidate' if error <= MAX_SUPPORT_ERROR else 'encoded_floor_height_mismatch',
            'vertical_residual': round(error, 5)}


def prospective_floor(words, position):
    summary, vertices, faces = patch.build_patch(words, position)
    report = {'status': summary['status']}
    for key in ('source_point_to_bilinear_y_residual', 'source_point_to_native_triangle_y_residual',
                'native_triangle_to_bilinear_error_bound'):
        if key in summary:
            report[key] = round(summary[key], 5)
    if vertices is None:
        return report
    mesh = scene.MountedTerrain((), (), tuple(vertices), tuple(faces))
    x, y, z = position
    error = abs(y - scene.support_height(mesh, x, z))
    patch.require(abs(error - summary['source_point_to_native_triangle_y_residual']) < 1e-9,
                  'Independent triangle interpolation disagreed with proposed original vertices')
    report.update(vertices=len(vertices), triangles=len(faces), independent_triangle_readback=True,
                  status='landing_local_floor_candidate' if error <= MAX_SUPPORT_ERROR else 'withheld_landing_height_mismatch')
    return report


def probe(*, source):
    position = admitted_position()
    current = classify_floor(current_floor(), position)
    report = {'kind': 'violet_poco_lighthouse_ground_preflight', 'sample_receipt_sha256': SAMPLE_SHA,
              'continued_player_samples_equal': True, 'original_violet_identity_frame': True, 'current_floor': current,
              'source_grid_checked': False, 'native_contact_at_landing_verified': False, 'payloads_staged': 0}
    if source:
        budget = patch._Budget()
        budget.deadline = START + 1.85
        budget.check()
        patch.measured_frame()
        words = patch.original_grid(patch.source_stamp(patch.IMAGE), budget)
        report.update(source_grid_checked=True, source_grid_sha256=patch.GRID_SHA,
                      source_floor=prospective_floor(words, position))
        budget.check()
    print(json.dumps(report, allow_nan=False), flush=True)


def self_test():
    vertices = ((0, 0, 0), (0, 512, 512), (512, 1024, 512), (512, 512, 0))
    mesh = scene.MountedTerrain((), (), vertices, ((0, 1, 2, 2), (0, 2, 3, 3)))
    assert classify_floor(mesh, (2., 1., .5)) == {'status': 'outside_encoded_floor', 'minimum_horizontal_clearance': 1.}
    assert classify_floor(mesh, (.5, 1., .5))['status'] == 'encoded_floor_contact_candidate'
    words = bytes(2 * patch.SIZE * patch.SIZE)
    x, z = (bound[0] + 20.5 * patch.TILE_SPACING / patch.GRID for bound in (patch.X_BOUNDS, patch.Z_CANDIDATE))
    assert prospective_floor(words, (x, 0., z))['status'] == 'landing_local_floor_candidate'
    assert prospective_floor(words, (x, 1., z))['status'] == 'withheld_original_point_y_outside_local_surface'
    print('Synthetic outside-floor, contact, candidate triangle and height-mismatch checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_mutually_exclusive_group(required=True)
    commands.add_argument('--self-test', action='store_true')
    commands.add_argument('--readback', action='store_true')
    commands.add_argument('--source', action='store_true')
    args = parser.parse_args()
    self_test() if args.self_test else probe(source=args.source)
