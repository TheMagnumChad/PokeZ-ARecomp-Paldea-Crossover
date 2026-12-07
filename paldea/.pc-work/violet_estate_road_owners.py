"""Name only the seven exact late archive ranges shared by both Violet estate approaches."""

import json
import re

from violet_opening_yard_owners import (BATTLE, SUMMARY, YARD, between, checked_replay, checked_route,
                                        checked_rows, overlap_count, owner_result, range_keys)
from violet_poco_path_owner_delta import frame_stamp
from violet_retained_field_owners import IMAGE, PROBE, READ_COUNT, RUN, TRACE_SHA, fingerprints, require
from violet_scene_bedroom_render_closure import verify_source_index
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


ROAD = 'bedroom-route-rotom-estate-road-01'
CAMERA = 'bedroom-route-rotom-estate-camera-01'
APPROACH = 'bedroom-route-rotom-estate-approach-01'
EARLY_YARD = 'bedroom-route-rotom-yard-estate-01'
LECHONK = 'bedroom-route-retained-lechonk-summary-01'
CHECKPOINT = 'bedroom-route-opening-rotom-handoff-01'
PINS = {
    ROAD: ('21d0013e02f1c578d33ce5b301bf39dbad022945781f3982fdd8b04a6b73616e',
           '73bacbfa7ab2782a9f5927c2bf5d046ab0a770bbc0c6ecc1f92bcd8680313008', 1186, CHECKPOINT),
    CAMERA: ('b1449e45d046bb5b8fce357ce4d6c4765e9093acedc4b077b443a2df2dcbbfbc',
             'd5913e5dfe33faca5617b5d9c9cb0919319706acf395e79c29487f310dfb85e6', 1219, CHECKPOINT),
    APPROACH: ('76bb1269e49aff0099ac2cfc39b02eef87f84d50f054a0b7e15135ee650f6192',
               '7ab8b0632adbdd62ba84f56ffd3318bc77950c5618af5162d7a9d8c5111a29ca', 1227, CHECKPOINT),
    EARLY_YARD: ('9c70189dced142e9fc82efe251b1063772e2897373f61660dcadd25ac102b757',
                 '36b127d6b6ff8ec4e79bfd23fe4f133ee301f57b91e226638371409e7d81d0fc', 1182, CHECKPOINT),
    LECHONK: ('62a3d89672a935309d70db6b36ba7760780b59fb786b8e2fcd7b0a35f29b72ff',
              '34758c2ba32c01d604a0223cf234d9a086eb292ffce12d0c556032f75679f221', 1311, 'retained-violet-profile'),
}
FRAMES = {
    ROAD: (('f09420.png', '26df0d794c8197f73b7ad87e51bab36ab5093b330b5476da969c6d535a496578'),),
    CAMERA: (('f09420.png', '7adbb5c13e41995fbabed17f41489044807a6db3ec4dcbc9012fedf68eee3fbd'),
             ('f10020.png', 'c76dd1fd0dd1e9b6cbd9f86a4af0d2d44c7650263d41a581f8a7218406575b74'),
             ('f10620.png', '6c620b39c8fb5374dee8f8344e8973aaf0ec83452c3b2c78beae015d278bfe4e')),
    APPROACH: (('f09420.png', '11664e319d2aa547705f1b3f68de1a114fc4d328bcca45ccaf1f97d654817c19'),
               ('f10020.png', '1ac93233aa26cd0f97fef81881e3fe3ae93bb61bfcf3e2e89e5ea647cc804b76')),
}
EXPECTED = ((3182519792, 2960464), (6400800864, 386352), (6573766192, 113024), (3354252368, 1776),
            (7930851104, 6336), (3121458256, 448), (5385614736, 1392))


def cuts(label, receipt, stat):
    start = getattr(stat, 'st_birthtime_ns', stat.st_ctime_ns)
    times = [(frame_stamp(PROBE / 'qa' / label, receipt, witness) - start) // 1_000_000
             for witness in FRAMES[label]]
    require(times == sorted(set(times)) and 0 < times[0] <= times[-1] < 230_000, 'estate_coarse_capture_window_changed')
    return times


def exact_ranges():
    retained = fingerprints()
    road, road_rows, road_stat = checked_replay(ROAD, PINS[ROAD], retained)
    camera, camera_rows, camera_stat = checked_replay(CAMERA, PINS[CAMERA], retained)
    approach, approach_rows, approach_stat = checked_replay(APPROACH, PINS[APPROACH], retained)
    expected_baseline = {'run': ROAD, 'receipt_sha256': PINS[ROAD][0], 'frame': 9420,
                         'frame_sha256': FRAMES[ROAD][0][1], 'checkpoint': CHECKPOINT}
    inputs = road['observed_inputs']
    require(len(inputs) == 7 and all(receipt['baseline'] == expected_baseline
            and receipt['observed_inputs'][:len(inputs)] == inputs
            and receipt['observed_inputs'][len(inputs)]['tick'] == 9550
            and receipt['bound_sha256'] == road['bound_sha256'] for receipt in (camera, approach)),
            'estate_exact_shared_road_baseline_changed')
    road_cut, = cuts(ROAD, road, road_stat)
    camera_cuts = cuts(CAMERA, camera, camera_stat)
    approach_cuts = cuts(APPROACH, approach, approach_stat)
    camera_before = [row for row in camera_rows if row[3] <= camera_cuts[0]]
    approach_before = [row for row in approach_rows if row[3] <= approach_cuts[0]]
    require(len(range_keys(road_rows)) == 1084 and range_keys(road_rows) == range_keys(camera_before)
            and range_keys(road_rows) == range_keys(row for row in road_rows if row[3] <= road_cut),
            'estate_exact_road_precut_range_inventory_changed')
    new_camera_rows = between(camera_rows, camera_cuts[1:])
    new_approach_rows = between(approach_rows, approach_cuts)
    late_camera = [row for row in camera_rows if row[3] > camera_cuts[0]]
    all_new = range_keys(late_camera) - range_keys(road_rows)
    require(len(late_camera) == 47 and len(all_new) == 18 and all_new <= range_keys(new_camera_rows)
            and all_new <= range_keys(approach_rows), 'estate_original_18_range_delta_changed')
    idle, _ = checked_rows(RUN, TRACE_SHA, READ_COUNT)
    early_yard, _ = checked_route(YARD, retained)
    _, early_estate, _ = checked_replay(EARLY_YARD, PINS[EARLY_YARD], retained)
    battle, _ = checked_route(BATTLE, retained)
    sprigatito, _ = checked_route(SUMMARY, retained)
    lechonk_receipt, lechonk, _ = checked_replay(LECHONK, PINS[LECHONK], retained)
    require(lechonk_receipt['retained_seed_sha256'] == retained['retained_seed_sha256'], 'estate_lechonk_summary_seed_changed')
    shared = all_new & range_keys(idle)
    require(len(shared) == 11 and all((all_new & range_keys(rows)) == shared for rows in (battle, sprigatito, lechonk)),
            'estate_11_repeated_poco_and_summary_ranges_changed')
    negatives = {ROAD: road_rows, YARD: early_yard, EARLY_YARD: early_estate, 'camera_before_shared_phase': camera_before,
                 'approach_before_shared_phase': approach_before, 'retained_poco_idle': idle,
                 BATTLE: battle, SUMMARY: sprigatito, LECHONK: lechonk}
    remaining = {(start, width) for start, width in all_new
                 if not any(overlap_count(rows, start, start + width) for rows in negatives.values())}
    require(remaining == set(EXPECTED) and remaining <= range_keys(new_approach_rows),
            'estate_seven_control_excluded_ranges_changed')
    timing = {'comparison_frame': 'f09420.png', 'camera_window_ms': camera_cuts[1:], 'approach_window_ms': approach_cuts,
              'road_reference_capture_sha256': FRAMES[ROAD][0][1]}
    return new_camera_rows, new_approach_rows, negatives, timing


def name_role(owner, suffix):
    if owner is None:
        return 'unnamed_or_cross_interval'
    name = owner.casefold()
    if name.startswith(('arc/pokemon', 'arc/worlddatapokemon')):
        return 'pokemon_filename_family'
    if name.startswith(('arc/ui', 'arc/message')):
        return 'ui_or_message_filename_family'
    if suffix in ('trmdl', 'trmsh', 'trmbf', 'trcol', 'trtrr', 'trscn', 'trwld') and name.startswith(
            ('arc/field', 'arc/worldscene', 'arc/worldfield')):
        return 'field_or_scene_resource_filename_candidate'
    return 'unclassified_owner_name'


def main():
    camera, approach, negatives, timing = exact_ranges()
    verify_source_index()
    before = source_stamp(IMAGE)
    starts, names, extent, _ = load_archive_index(IMAGE)
    owners = []
    for key in EXPECTED:
        result = owner_result(key, starts, names, extent, camera, approach, negatives)
        result['camera_occurrences'] = result.pop('opening_exit_occurrences')
        result['approach_occurrences'] = result.pop('post_rotom_occurrences')
        result['owner_name_role'] = name_role(result['contained_owner'], result['owner_suffix'])
        owners.append(result)
    require(source_stamp(IMAGE) == before, 'estate_original_romfs_changed')
    print(json.dumps({'exact_ranges': owners, 'coarse_png_write_timing': timing,
                      'camera_new_ranges': 18, 'repeated_poco_or_summary_ranges': 11,
                      'pack_payloads_opened': 0, 'landmark_model_or_player_tile_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'violet_estate_exact_owner_join_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
