"""Replay the exact position-only sleeve candidate in the existing private pose control."""

from argparse import ArgumentParser
from hashlib import sha256
import json

from story_avatar_uniform_bottoms_pilot import LIMIT, mounted_readback, pose_capture_digests
from story_avatar_uniform_native_skin_pilot import LAYER, NAME as BASE_NAME, RUN as BASE
from story_avatar_uniform_right_elbow_scope import result_for
from story_avatar_uniform_sleeve_weighted_refit import USED_STOCK_POSES, probe
from story_avatar_uniform_tops_pilot import FILE_PATHS, UPPER_BUFFER
from verify_violet_academy_walk_runtime import completed_run
from violet_scene_stage import asset_path
from za_academy_area_registry import SAVE_BYTES, SAVE_MAIN
from za_native_scene_delivery import QA
from za_native_station_profile_diff import WORK, bounded_bytes, load_control


NAME, RUN = 'violet-uniform-sleeve-weighted-01', 'za-uniform-sleeve-weighted-01'
IN_FLIGHT = f'paldea-story-avatar-{RUN}'
PREFLIGHT = 'paldea-story-avatar-uniform-sleeve-weighted-refit-01'
PREFLIGHT_SHA = '0444773fb973c28a8a7d7ab75883f78dff494b289edf70f7dbdaaf2cb1e40bff'
CANDIDATE_SHA = '8c5b42ddac454e2d0d23a6a1e2a89572b7c489f69bff01808b51f5192d8b537e'
BASE_CONTROL_SHA = '12e70d0eccfbc8aeb25d8b20f4ff2babd4502a99e4a96285d67b4ab2d790d7dc'
SAVE_SHA = 'e2b55d888a2e00cdb7f817590d702b7fa360dafcbea96aa9d30a2cbab3dd6e84'
KEY = 'violet_uniform_bottoms_pilot_ingredient'


def control():
    baseline, digest = load_control(WORK / f'story-avatar-{BASE}.json')
    path = WORK / f'story-avatar-{RUN}.json'
    variant, _ = load_control(path)
    if (digest != BASE_CONTROL_SHA or baseline[KEY] != BASE_NAME or variant != baseline | {'label': RUN, KEY: NAME}
            or not set(USED_STOCK_POSES) <= set(variant['capture_frames'])):
        raise ValueError('The isolated sleeve diagnostic must use the exact mixed-skin poses and input')
    for source in (QA / baseline['qa_save_seed'], QA / BASE):
        check_save(source)
    return path, variant


def check_save(root):
    raw = bounded_bytes(root / SAVE_MAIN, SAVE_BYTES)
    if (len(raw), sha256(raw).hexdigest()) != (SAVE_BYTES, SAVE_SHA):
        raise ValueError('The exact matched native-skin Save changed')


def diagnostic_scope(proof):
    held = proof['held_sleeve_landmark_distances']
    if (proof['candidate_passed'] is not False or proof['in_memory_refit_sha256'] != CANDIDATE_SHA
            or proof['stock_skin_index_and_corner_bytes_identical'] is not True
            or proof['only_exact_donor_cloth_lod0_xyz_changed'] is not True
            or proof['triangle_degeneracy']['introduced_degenerate'] or proof['newly_split_original_geometric_welds']
            or proof['vertices']['changed_vertices'] != 1343 or set(held) != {'left', 'right'}
            or any(rows['upper']['refit_within_original_fold_variation'] is not False
                   or rows['elbow']['refit_within_original_fold_variation'] is not True for rows in held.values())):
        raise ValueError('The specific structurally safe diagnostic and original shoulder holdout refusal changed')
    return proof['unchanged_other_asset_sha256'] | {UPPER_BUFFER: CANDIDATE_SHA}


def mount(name, data):
    if name != NAME or data != QA / RUN / 'data' or data.resolve(strict=True) != data or (data / 'mods').exists():
        raise ValueError('Expected the exact fresh private sleeve diagnostic mount')
    control()
    check_save(data.parent)
    expected = result_for(PREFLIGHT, PREFLIGHT_SHA)
    digests = diagnostic_scope(expected)
    assets = {}
    if (probe(replay_assets=assets) != expected or set(assets) != FILE_PATHS
            or {path: sha256(body).hexdigest() for path, body in assets.items()} != digests):
        raise ValueError('Only the exact sealed position-only candidate may be rendered in this private trial')
    for path, body in assets.items():
        target = data / LAYER / asset_path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(body)


def verify():
    _, variant = control()
    run = QA / RUN
    completed_run(run, IN_FLIGHT, variant['capture_frames'])
    check_save(run)
    proof = result_for(PREFLIGHT, PREFLIGHT_SHA)
    digests = diagnostic_scope(proof)
    assets, rows = {}, []
    for path, digest in digests.items():
        relative = LAYER / asset_path(path)
        body = bounded_bytes(run / 'data' / relative, LIMIT)
        if sha256(body).hexdigest() != digest:
            raise ValueError('Wrong refit buffer or original peer bytes after the native replay')
        rows.append({'logical_path': path, 'size': len(body)})
        assets[relative] = body
    data = run / 'data'
    if ({path.relative_to(data) for path in (data / 'mods').rglob('*') if path.is_file()} != assets.keys()
            or set(digests) != FILE_PATHS):
        raise ValueError('The diagnostic mounted files outside the exact four-file mixed uniform')
    return {'run': RUN, 'preflight_sha256': PREFLIGHT_SHA, 'mounted_full_read_bytes': mounted_readback(run, {'files': rows}, assets),
            'mounted_lod0_cloth_buffer_sha256': CANDIDATE_SHA, 'same_authenticated_save_bytes': True,
            'native_skin_and_other_three_asset_bytes_preserved': True,
            'matched_pose_capture_digests': pose_capture_digests((BASE, RUN), frames=USED_STOCK_POSES),
            'held_geometry': proof['held_sleeve_landmark_distances'], 'final_fitting_candidate_passed': False,
            'visual_review_required': True}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        print(json.dumps(verify(), allow_nan=False), flush=True)
    else:
        from run_unified_za_qa import main

        raise SystemExit(main(control()[0]))
