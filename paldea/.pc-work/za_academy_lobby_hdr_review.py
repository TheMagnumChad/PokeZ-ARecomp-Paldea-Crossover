"""Measure fixed display-luma crops in the matched Academy HDR replay."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

from verify_violet_academy_walk_runtime import PRIVATE, completed_run
from za_academy_arch_emission import TRMTR_SHA
from za_academy_arch_hdr import GAIN, SOURCE_SHA
from za_academy_arch_hdr_mount import NEW_RELOCATION
from za_academy_independent_scene import HDR_LIGHTMAP, HDR_RUN as RUN, NUMBERED
from za_academy_lobby_light import BASE, BASE_CONTROL_SHA, BASE_FRAMES, BASE_MAIN_SHA, BASE_RECEIPT_SHA, BASE_REGISTRY, frame, require
from za_native_scene_delivery import QA
from za_native_station_profile_diff import MAX_FRAME_BYTES, WORK, bounded_bytes, load_control


SIZE = (2880, 1620)
BASE_PROFILE_SHA = 'b9132916eda033c13c855d7df7bf6678b306ffc19ae79d7e20abf9b060e22f42'
# Rectangles were fixed against the two sealed baseline frames before reading the HDR captures.
CROPS = {'pillar': (1845, 108, 1998, 774), 'far_wall': (1485, 144, 1782, 630),
         'floor': (1917, 990, 2484, 1404), 'door_control': (2115, 108, 2610, 783)}
BRIGHT = 240


def pinned(path, limit, digest):
    require(isinstance(digest, str) and re.fullmatch('[0-9a-f]{64}', digest), 'An exact lowercase SHA-256 pin is required')
    raw = bounded_bytes(path, limit)
    require(sha256(raw).hexdigest() == digest, f'The sealed {path.name} changed')
    return raw


def profile_and_receipt(label, profile_sha, receipt_sha):
    job = f'paldea-unified-za-{label}'
    pinned(PRIVATE / 'runs' / job / 'profile.json', 16 << 10, profile_sha)
    native = json.loads(pinned(QA / label / 'receipt.json', 64 << 10, receipt_sha))
    completed_run(QA / label, job, BASE_FRAMES)
    area = native['academy_area_registry']
    scene, save = area['independent_scene'], area['save']
    require(native['explicit_private_desktop_requested'] is True and native['global_input_or_desktop_switch'] is False
            and area['mode'] == 'academy-registry-own-scene' and (area['size'], area['sha256']) == BASE_REGISTRY
            and area['complete_loose_registry_read'] is True and scene['complete_scene_paths'] == [NUMBERED]
            and (scene['complete_renderer_files'], scene['complete_colliders'], scene['staged_assets_with_stock_path_overlap']) == (388, 17, 0)
            and (save['initial_private_main_sha256'], save['final_private_main_sha256']) == (BASE_MAIN_SHA,) * 2
            and all(save[key] is True for key in ('native_area_id_retained', 'same_ordered_party',
                    'final_main_matches_input', 'final_native_authentication_verified')),
            'Expected both completed independent Academy replays with the same authenticated seed and room')
    return area


def luma(label, number, digest):
    blob = pinned(frame(QA / label, number), MAX_FRAME_BYTES, digest)
    with Image.open(BytesIO(blob), formats=('PNG',)) as png:
        require(png.size == SIZE, 'The authenticated Academy captures must have the calibrated resolution')
        return np.asarray(png.convert('L'))


def crop(image, box, dx=0, dy=0):
    left, top, right, bottom = box
    return image[top + dy:bottom + dy, left + dx:right + dx]


def gradient(region):
    region = region[::3, ::3].astype(np.float64)
    return np.concatenate((np.diff(region, axis=0).ravel(), np.diff(region, axis=1).ravel()))


def similarity(a, b):
    denominator = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / denominator) if denominator else 0.0


def alignment(before, after, rectangle):
    ref = gradient(crop(before, rectangle))
    exact = similarity(ref, gradient(crop(after, rectangle)))
    shifted = max(similarity(ref, gradient(crop(after, rectangle, x, y)))
                  for x in (-3, 0, 3) for y in (-3, 0, 3) if x or y)
    return exact, shifted


def stats(pixels):
    bins = np.bincount(pixels.ravel(), minlength=256)
    return {'mean': float(pixels.mean()), 'p95': int(np.searchsorted(bins.cumsum(), (95 * pixels.size + 99) // 100)),
            'pct_above_240': 100 * int(bins[BRIGHT + 1:].sum()) / pixels.size}


def compare(before, after, crops=CROPS):
    door, shifted = alignment(before, after, CROPS['door_control'])
    pillar = similarity(gradient(crop(before, CROPS['pillar'])), gradient(crop(after, CROPS['pillar'])))
    qualified = door >= .90 and door + .002 >= shifted and pillar >= .85
    result = {'alignment_qualified': qualified, 'door_edge_cosine': round(door, 6),
              'best_nearby_shifted_door_edge_cosine': round(shifted, 6), 'pillar_edge_cosine': round(pillar, 6)}
    if qualified:
        result['crops'] = {}
        for name, box in crops.items():
            a, b = (stats(crop(image, box)) for image in (before, after))
            result['crops'][name] = {key: {'baseline': round(a[key], 6), 'hdr': round(b[key], 6),
                                           'delta': round(b[key] - a[key], 6)} for key in a}
    return result


def review(receipt_sha, profile_sha):
    control, control_sha = load_control(WORK / f'unified-za-{BASE}.json')
    candidate, _ = load_control(WORK / f'unified-za-{RUN}.json')
    require(control_sha == BASE_CONTROL_SHA and control['input'] == '900:A:10'
            and control['capture_frames'] == list(BASE_FRAMES) and candidate == control | {'label': RUN},
            'Expected the exact same camera, input and save control in both arms')
    profile_and_receipt(BASE, BASE_PROFILE_SHA, BASE_RECEIPT_SHA)
    proof = profile_and_receipt(RUN, profile_sha, receipt_sha)['academy_arch_hdr']
    key_frames = proof['candidate_frame_sha256']
    texture = proof['texture']
    require(proof['baseline_frame_sha256'] == {str(n): digest for n, digest in BASE_FRAMES.items()}
            and set(key_frames) == {str(n) for n in BASE_FRAMES} and proof['stock_native_format'] == '0x1505'
            and proof['stock_material_sha256'] == TRMTR_SHA and proof['linear_lightmap_rgb_gain'] == GAIN
            and proof['original_texture_sha256'] == SOURCE_SHA and proof['original_alpha_selector'] == 1
            and texture['logical_path'] == HDR_LIGHTMAP
            and texture['expected_bytes'] == NEW_RELOCATION + 104 and texture['complete_native_read_range'] is True,
            'Expected the complete exact Academy HDR LightMap variant and all matched capture hashes')
    results = {n: compare(luma(BASE, n, digest), luma(RUN, n, key_frames[str(n)])) for n, digest in BASE_FRAMES.items()}
    return {'kind': 'academy_matched_hdr_display_luma', 'candidate_receipt_sha256': receipt_sha,
            'candidate_profile_sha256': profile_sha, 'crop_pixels_left_top_right_bottom': CROPS,
            'calibration': 'baseline_anchored_fixed_picture_rectangles', 'metric': '8_bit_display_luma',
            'all_frames_aligned': all(row['alignment_qualified'] for row in results.values()),
            'frames': results, 'exposure_state_measured': False}


def self_test():
    source = np.random.default_rng(441).integers(30, 190, (100, 100), dtype=np.uint8)
    transformed = (source.astype(np.uint16) * 3 // 4).astype(np.uint8)
    box = (20, 20, 80, 80)
    exact, shifted = alignment(source, transformed, box)
    assert exact > .99 and shifted < .10 and stats(crop(transformed, box))['mean'] < stats(crop(source, box))['mean']
    exact, shifted = alignment(source, np.roll(transformed, 3, axis=0), box)
    assert exact < .10 and shifted > .99
    assert stats(np.array([[240, 241, 255]], dtype=np.uint8)) == {'mean': 736 / 3, 'p95': 255, 'pct_above_240': 200 / 3}
    print('Synthetic aligned attenuation, shifted rejection and luma cutoff passed.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--candidate-receipt-sha256')
    cli.add_argument('--candidate-profile-sha256')
    cli.add_argument('--self-test', action='store_true')
    args = cli.parse_args()
    if args.self_test:
        self_test()
    else:
        print(json.dumps(review(args.candidate_receipt_sha256, args.candidate_profile_sha256), allow_nan=False))
