"""Count all numerically compatible stock Spewpa points near the sealed Poco sample."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
from hashlib import sha256
import json
from math import dist

from run_violet_reference_qa import POCO_PATH, REVIEWED_COMMITS
from story_violet_encounter_setting_member import verified_source
from violet_poco_encounter_policy import POCO_KEY, POCO_SHA, PROJECTION_SHA, exact_member
from violet_poco_encounter_point_projection import (Archive, GENERIC, IMAGE, LOG_SHA, OWNER, SPAN, Schema, _Budget,
                                                    fnv, live_points, parser_contract, point_rows, source_stamp)
from violet_scene_enrollment_attribution import PRIVATE, PROBE, bounded, require


PROJECTION_JOB = 'paldea-violet-poco-encounter-point-projection-02'
COMPARE_JOB = 'paldea-violet-compass-spewpa-source-points-02'
COMPARE_SHA = 'b011ff756166fafda4091341e96f05e7be62e3a77737d161cd2d35fd3ac6ad31'
POLICY_JOB = 'paldea-violet-compass-restored-form-policy-01'
POLICY_SHA = '4e43130b6c5890da37bc06f7acd6453d35f0541399f5d8943cabb46ae87ce0ae'
LEVEL_JOB = 'paldea-violet-poco-field-levels-01'
LEVEL_SHA = '90b1ca87458b0f79d1c826231134aa2e9d7539ef8e9473d39165de60ab284f74'
TIME_LIMIT, RADIUS = 0.85, 200
KEY, AREAS, LEVELS, BIOME, SUBSTANCE = (665, 18), (1, 5, 7), (8, 20), 15, 17
POINT_PATH = 'world/data/encount/point_data/point_data/encount_data_100000.bin'
STOCK_ROWS, STOCK_BYTES, STOCK_ENCODED = 72_239, 1_733_760, 747_005
STOCK_COUNTS = ((1, 18, 5), (5, 27, 27), (7, 4, 4))


def released(job, digest, *, final_line=False):
    root = PRIVATE / 'runs' / job
    raw, _ = bounded(root / 'child.log', 32 << 10)
    profile, _ = bounded(root / 'profile.json', 16 << 10)
    lease = json.loads(profile)
    require(sha256(raw).hexdigest() == digest and (lease['label'], lease['status'], lease['exit_code']) == (job, 'passed', 0)
            and lease['all_children_exited'] is True and lease['lease_released'] is True,
            'The exact released scope or receipt changed')
    return json.loads(raw.splitlines()[-1] if final_line else raw)


def admission():
    comparison, policy, projection = (released(job, digest) for job, digest in
                                      ((COMPARE_JOB, COMPARE_SHA), (POLICY_JOB, POLICY_SHA), (PROJECTION_JOB, PROJECTION_SHA)))
    levels = released(LEVEL_JOB, LEVEL_SHA, final_line=True)
    checkpoint_sha, _ = REVIEWED_COMMITS[POCO_PATH]
    checkpoint, _ = bounded(PROBE / 'qa' / POCO_PATH / 'receipt.json', 64 << 10)
    require(sha256(checkpoint).hexdigest() == levels['checkpoint_receipt_sha256'] == checkpoint_sha
            and levels['exact_poco_trail_seed'] is True and levels['scripted_continue_only'] is True
            and levels['original_committed_and_working_main_preserved'] is True,
            'The signed Poco checkpoint or exact Continue corroboration changed')
    fields = policy['source_fields']
    require(policy['source_species_form'] == list(KEY) and policy['edition_union_eligible'] is True
            and all(fields[name]['value_verified'] for name in ('area', 'biome1', 'minlevel', 'maxlevel'))
            and fields['area']['value'] == ','.join(map(str, AREAS)) and fields['biome1']['value'] == BIOME
            and (fields['minlevel']['value'], fields['maxlevel']['value']) == LEVELS
            and comparison['source_policy_sha256'] == POLICY_SHA and comparison['original_point_member_sha256'] == POCO_SHA
            and comparison['candidate_placement_coverage']['stock_candidate_rows'] == sum(count for _, _, count in STOCK_COUNTS)
            and comparison['original_point_counts'] == [dict(area=area, substance=SUBSTANCE, numeric_biome_matches=points,
                overlapping_level_band=eligible) for area, points, eligible in STOCK_COUNTS],
            'The exact retained original Spewpa numeric source criteria changed')
    same, = (row for row in projection['members'] if row.get('decoded_sha256') == POCO_SHA)
    require(projection['live_log_sha256'] == LOG_SHA and projection['schema_sha256'] == GENERIC[3] and projection['owner'] == OWNER
            and (projection['player_positions'], projection['reflected_inline_point_stride'],
                 projection['reflected_inline_point_alignment']) == (1, 24, 4)
            and (same['status'], same['member_fnv'], same['encoded_bytes'], same['decoded_size_declared'], same['counts']['point_rows'])
            == ('complete_point_schema_projection', f'{POCO_KEY:016x}', STOCK_ENCODED, STOCK_BYTES, STOCK_ROWS)
            and fnv(POINT_PATH) == POCO_KEY
            and projection['members_with_points_within_25_of_player_and_any_fletchling'] == [same['member_fnv']],
            'The exact original same-world point frame or projection changed')
    player, *_ = live_points()
    return player, checkpoint_sha


def stock_points(budget):
    stamp, _ = verified_source()
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == SPAN, 'The exact original point owner extent changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        schema_key, schema_size, _, schema_sha = GENERIC
        schema = Schema(exact_member(archive, schema_key, schema_size, schema_sha))
        data = exact_member(archive, POCO_KEY, STOCK_BYTES, POCO_SHA, STOCK_ENCODED)
        require(set(archive.opened) == {OWNER} and archive.total_read == SPAN[1] and source_stamp(IMAGE) == stamp,
                'The exact stock point source changed or exceeded its one-owner bound')
    return point_rows(data, budget, parser_contract(schema), area_biomes={(area, BIOME) for area in AREAS})


def summarize(points, player, radius):
    counts = {area: {'numeric_selector_rows_on_member': 0, 'in_band_rows_on_member': 0,
                     'nearby_numeric_selector_rows': 0, 'nearby_in_band_rows': 0} for area in AREAS}
    nearest = None
    for xyz, (low, high), (area, biome, substance) in points:
        if area not in counts or (biome, substance) != (BIOME, SUBSTANCE):
            continue
        group = counts[area]
        group['numeric_selector_rows_on_member'] += 1
        in_band = low <= high and low <= LEVELS[1] and LEVELS[0] <= high
        group['in_band_rows_on_member'] += in_band
        distance = dist(xyz, player)
        if distance <= radius:
            group['nearby_numeric_selector_rows'] += 1
            if in_band:
                group['nearby_in_band_rows'] += 1
                nearest = distance if nearest is None else min(nearest, distance)
    return {'counts_by_numeric_area': counts,
            'nearby_in_band_rows_total': sum(group['nearby_in_band_rows'] for group in counts.values()),
            'nearest_nearby_in_band_euclidean_world_units': round(nearest, 3) if nearest is not None else None}


def probe():
    deadline = STARTED + TIME_LIMIT
    player, checkpoint = admission()
    require(monotonic() < deadline, 'The one-second scope expired before the original member read')
    budget = _Budget()
    budget.deadline = deadline
    result = summarize(stock_points(budget), player, RADIUS)
    require(tuple((area, row['numeric_selector_rows_on_member'], row['in_band_rows_on_member'])
                  for area, row in result['counts_by_numeric_area'].items()) == STOCK_COUNTS
            and monotonic() < deadline, 'The original stock selector census changed or the one-second scope expired')
    return {'kind': 'violet_stock_spewpa_numeric_points_near_poco_checkpoint', 'species_form': list(KEY),
            'point_member_sha256': POCO_SHA, 'projection_receipt_sha256': PROJECTION_SHA, 'checkpoint_receipt_sha256': checkpoint,
            'source_numeric_biome': BIOME, 'point_numeric_substance': SUBSTANCE, 'source_level_range': LEVELS,
            'radius_world_units': RADIUS, 'stationary_samples': 1, **result,
            'gameplay_mapping_or_route_reachability_verified': False, 'raw_positions_emitted': False}


def self_test():
    points = [((3, 4, 0), (5, 8), (1, 15, 17)), ((0, 3, 0), (2, 4), (1, 15, 17)),
              ((0, 2, 0), (8, 20), (1, 15, 6)), ((0, 6, 0), (8, 20), (5, 15, 17)),
              ((0, 2, 0), (20, 21), (7, 15, 17)), ((0, 1, 0), (20, 19), (7, 15, 17))]
    result = summarize(points, (0, 0, 0), 5)
    assert result['nearby_in_band_rows_total'] == 2 and result['nearest_nearby_in_band_euclidean_world_units'] == 2
    assert result['counts_by_numeric_area'][1] == {'numeric_selector_rows_on_member': 2, 'in_band_rows_on_member': 1,
                                                  'nearby_numeric_selector_rows': 2, 'nearby_in_band_rows': 1}
    assert result['counts_by_numeric_area'][5]['in_band_rows_on_member'] == 1
    assert summarize(points, (0, 0, 0), 1)['nearest_nearby_in_band_euclidean_world_units'] is None
    print('Inclusive radius and source levels, full numeric census, and incompatible controls passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--check-inputs', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.probe:
        print(json.dumps(probe(), allow_nan=False), flush=True)
    elif args.check_inputs:
        _, checkpoint = admission()
        print(json.dumps({'projection_receipt_sha256': PROJECTION_SHA, 'checkpoint_receipt_sha256': checkpoint}), flush=True)
    else:
        self_test()
