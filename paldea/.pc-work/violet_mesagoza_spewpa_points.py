"""Rank the sealed stock Area One Spewpa source candidates against the native landmark sample."""

from time import monotonic

START = monotonic()

from argparse import ArgumentParser
import json
from pathlib import Path

import run_violet_mesagoza_field_sample as sample
import violet_compass_spewpa_poco_nearby as original
import violet_mesagoza_spewpa_rank as ranking


SAMPLE_JOB = 'paldea-violet-mesagoza-field-sample-01'
SAMPLE_RECEIPT = 'aef02e4239da3034dff6df760c2559d350ca020e387eda6d0d1e5716abfc02c2'
SAMPLE_RELEASE = '3a45070a8c4e3b01063f835d2f610028c6aeea5eaa4cab95ec662ca02af6facf'
SAMPLE_FRAME = 'ca31eb6c30d67791aa89400e05aca52e999b0ba3bee72dce027243b2036b1292'
SAMPLE_LOG = '36ba0bcebdd64496a798428951a7cedb32e939b0dcd1cbea5c87a76e0023c43d'
SAMPLE_SCRIPT = 'f4eea47a153d18dd5a8ddbf36d4c906c44f6ecbbd1b706728d46bfdab3dd9f32'
RANK_SCRIPT = '40b152b8cd396844d482d89c1c746c7df9c0df4f4ff481d1e86866274c683d9c'


def admission():
    sealed = sample.trace.sealed
    base = sample.base
    sealed(Path(sample.__file__).resolve(), 32 << 10, SAMPLE_SCRIPT)
    sealed(Path(ranking.__file__).resolve(), 16 << 10, RANK_SCRIPT)
    profile = json.loads(sealed(base.PRIVATE / 'runs' / SAMPLE_JOB / 'profile.json', 16 << 10, SAMPLE_RELEASE))
    out = base.PRIVATE / sample.RUN
    receipt = json.loads(sealed(out / 'receipt.json', 16 << 10, SAMPLE_RECEIPT))
    if ((profile['label'], profile['status'], profile['exit_code']) != (SAMPLE_JOB, 'passed', 0)
            or not profile['all_children_exited'] or not profile['lease_released']
            or receipt['kind'] != 'violet_mesagoza_south_native_field_pose' or receipt['observer_hooks_restored'] is not True
            or receipt['exact_mesagoza_south_seed'] is not True or receipt['private_source_preserved'] is not True
            or receipt['scripted_continue_only'] is not True or receipt['ordered_stable_pose_cohorts'] is not True
            or receipt['global_input_or_desktop_switch'] is not False
            or receipt['checkpoint_receipt_sha256'] != sample.SAVE_RECEIPT or receipt['exact_source_main_sha256'] != sample.COMMITTED[1]
            or receipt['frame_sha256'] != SAMPLE_FRAME or receipt['game_log_sha256'] != SAMPLE_LOG):
        raise ValueError('The exact released Mesagoza South pose and matching landmark review changed')
    sealed(out / 'frames/f03780.png', 16 << 20, SAMPLE_FRAME)
    if base.bounded(out / 'input.txt', 64)[0] != base.CONTINUE:
        raise ValueError('Expected one A-only Continue from the exact private checkpoint')
    raw = sealed(out / 'game.log', 16 << 20, SAMPLE_LOG)
    log = raw.decode('utf-8', errors='replace').replace('\r\n', '\n')
    normalized = log.replace(sample.RESTORED, sample.DETACH)
    trace = sample.trace.trace_receipt(normalized)
    if trace['field_pose_brackets'] != receipt['field_pose_brackets']:
        raise ValueError('The two bounded native field pose cohorts changed')
    _, _, cohorts = sample.trace.pose_markers(normalized.splitlines())
    return tuple(rows[0][2] for rows in cohorts)


def probe():
    deadline = START + original.TIME_LIMIT
    positions = admission()
    original.admission()  # Preserve the released numeric selector, source member and reflection proof.
    if monotonic() >= deadline:
        raise ValueError('The bounded source-read interval expired before decoding')
    budget = original._Budget()
    budget.deadline = deadline
    points = ranking.rank(original.stock_points(budget), positions)
    if monotonic() >= deadline:
        raise ValueError('The bounded source-read interval expired during the ranking')
    return {'kind': 'violet_mesagoza_south_area_one_spewpa_source_proximity', 'species_form': list(original.KEY),
            'source_point_member_sha256': original.POCO_SHA, 'source_point_comparison_sha256': original.COMPARE_SHA,
            'source_policy_sha256': original.POLICY_SHA, 'landmark_sample_receipt_sha256': SAMPLE_RECEIPT,
            'selected_area_biome_substance': [1, original.BIOME, original.SUBSTANCE], 'source_level_range': list(original.LEVELS),
            **points, 'geometry_conditional_on_common_live_and_source_frame': True,
            'live_flower_landscape_or_encounter_spawn_verified': False, 'traversable_path_verified': False,
            'raw_coordinates_emitted': False}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--check-inputs', action='store_true')
    args = parser.parse_args()
    if args.probe:
        print(json.dumps(probe(), allow_nan=False), flush=True)
    else:
        admission()
        original.admission()
        print('Exact signed landmark and original stock selector authorities checked.', flush=True)
