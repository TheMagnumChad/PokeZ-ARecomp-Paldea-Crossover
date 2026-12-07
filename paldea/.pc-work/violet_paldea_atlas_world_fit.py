"""Check signed South Province world positions against the private atlas."""

from argparse import ArgumentParser
from collections import Counter
import json
from math import atan2, degrees, isclose

import numpy as np
from PIL import Image

import violet_mesagoza_spewpa_points as mesagoza
import violet_paldea_map_affine_fit as atlas_fit
import violet_poco_fly_sample as fly
import violet_poco_lighthouse_ground_preflight as lighthouse
import violet_south_road_pose as road


ROAD_RUN = 'paldea-violet-south-road-pose-01'
ROAD_RELEASE = '2212711e89337c4af21258c23e24f9e32a491fb2be69ab50fd95b04efe13cac0'
ROAD_RECEIPT = 'fafc2fc57e59c22568923902d1bc6116f81a6128a70d19c5a6a334a2ebc70868'
ROAD_LOG = 'c94e4e60f63fb875daa2b6d255a4d040f246947561121f528d502228f7580a60'
HOLD_FRAME = '07416fd2b5cc79ad98d25545e1dc1e97f2cc1c31142aa91fe57d5c342f44ff64'
WIDE_PORTRAIT = complex(239.5, 134.5)
MESAGOZA_SHIFT = complex(-24.633, -68.983)
ROAD_PORTRAIT = complex(199, 63.5)
CLOSE_TO_WIDE = .428764


def road_position():
    road.release(ROAD_RUN, ROAD_RELEASE)
    root = road.base.PRIVATE / road.RUN
    sealed = atlas_fit.sealed
    receipt = json.loads(sealed(root / 'receipt.json', 64 << 10, ROAD_RECEIPT))
    if (receipt['seed_receipt_sha256'], receipt['game_log_sha256'], receipt['script_sha256'],
            receipt['private_source_preserved']) != (road.SEED_SHA, ROAD_LOG, road.SCRIPT_SHA, True):
        raise ValueError('The sealed road pose provenance changed.')
    script = sealed(root / 'input.txt', 8 << 10, road.SCRIPT_SHA)
    log = sealed(root / 'game.log', 16 << 20, ROAD_LOG).decode('utf-8', errors='replace')
    road.read_trace(log, road.events(script), road.FRAMES)
    _, start, tail = log.partition('[host] input: script frame 1051 tick 2101: A')
    between_edges, end, _ = tail.partition('[host] input: script frame 1951 tick 3901: LSTICK')
    if not start or not end:
        raise ValueError('Expected the reviewed pre-movement window.')
    samples = [mark.groups() for line in between_edges.splitlines()
               if (mark := road.SAMPLE.fullmatch(line)) and mark[3] == '1']
    groups = Counter(int(row[0]) for row in samples)
    stable = {tuple(map(float, row[3:])) for row in samples}
    if groups != Counter(dict.fromkeys(range(300, 781, 15), 6)) or len(stable) != 1:
        raise ValueError('The signed stationary road pose cohorts changed.')
    x, y, z, current_x, current_y, current_z = stable.pop()
    if (x, y, z) != (current_x, current_y, current_z):
        raise ValueError('The two endpoint poses differ in the stationary interval.')
    return complex(x, z)


def held_frame():
    root = fly.link.BASE / 'qa' / fly.ARMS['hold']
    receipt = json.loads(atlas_fit.sealed(root / 'receipt.json', 256 << 10, fly.HISTORICAL_HOLD))
    if (receipt['passed'], receipt['source_checkpoint_unchanged'], receipt['supplied_seed_receipt_sha256'],
            receipt['supplied_main_sha256'], receipt['frame_sha256']['f05280.png']) != (
            True, True, road.SEED_SHA, road.SEED_MAIN_SHA, HOLD_FRAME):
        raise ValueError('The road map frame no longer joins the signed road pose seed.')
    return atlas_fit.frame(root, receipt, 5280)


def held_terrain(atlas, image, wide_scale):
    spacing = wide_scale / CLOSE_TO_WIDE
    left, top = atlas_fit.APERTURE[:2]
    width, height = 96, 48
    cropped = image.transform((width, height), Image.Transform.EXTENT,
                              (left, top, left + width * spacing, top + height * spacing),
                              resample=Image.Resampling.BILINEAR)
    x = left + (np.arange(width)[None, :] + .5) * spacing
    y = top + (np.arange(height)[:, None] + .5) * spacing
    portrait = (abs(x - ROAD_PORTRAIT.real) <= 22) & (abs(y - ROAD_PORTRAIT.imag) <= 22)
    controls = (x < 111) | ((abs(x - 240) <= 25) & (abs(y - 135) <= 37))
    sample = atlas_fit.signatures.features(np.asarray(cropped, dtype=np.uint8), ~(portrait | controls))[0]
    result = atlas_fit.search(atlas_fit.spectra(atlas), atlas.shape, sample)
    row, col = map(int, np.unravel_index(result.argmax(), result.shape))
    best = (float(result[row, col]), float(col), float(row))
    result[max(0, row - 18):row + 19, max(0, col - 18):col + 19] = atlas_fit.UNQUALIFIED
    competitor = float(result.max())
    for step in (1., .5, .25, .125):
        _, cx, cy = best
        for dx in (-step, 0., step):
            for dy in (-step, 0., step):
                best = max(best, (atlas_fit.score(atlas, sample, cx + dx, cy + dy), cx + dx, cy + dy))
    correlation, x0, y0 = best
    marker = complex(x0, y0) + (ROAD_PORTRAIT - complex(left, top)) / spacing - complex(.5, .5)
    return marker, correlation, correlation - competitor


def screen_to_atlas(point, aperture, origin, scale):
    return origin + (point - aperture) / scale - complex(.5, .5)


def check():
    fit = atlas_fit.fit()
    if fit['status'] != 'qualified_local_numeric_atlas_to_native_aperture' or fit['orientation'] != 0:
        raise ValueError('The original Lighthouse to atlas affine fit no longer qualifies.')
    scale = fit['screen_px_per_atlas_feature']
    origin = complex(*fit['atlas_feature_start_xy'])
    aperture = complex(*fit['screen_crop_origin_xy'])
    atlas, digest = atlas_fit.load_atlas()
    if digest != fit['signature_sha256']:
        raise ValueError('The private atlas changed during calibration.')
    measured, terrain_score, terrain_margin = held_terrain(atlas, held_frame(), scale)
    report = {'kind': 'violet_south_province_private_world_to_atlas_fit', 'signature_sha256': digest,
              'lighthouse_pose_receipt_sha256': lighthouse.SAMPLE_SHA,
              'mesagoza_pose_receipt_sha256': mesagoza.SAMPLE_RECEIPT,
              'road_pose_receipt_sha256': ROAD_RECEIPT, 'held_map_receipt_sha256': fly.HISTORICAL_HOLD,
              'held_terrain_correlation': round(terrain_score, 5),
              'held_terrain_competing_peak_margin': round(terrain_margin, 5)}
    if terrain_score < .45 or terrain_margin < .10:
        return report | {'status': 'withheld_third_terrain_peak'}
    lx, _, lz = lighthouse.admitted_position()
    first, second = mesagoza.admission()
    if first != second:
        raise ValueError('The two Mesagoza source poses differ.')
    mx, _, mz = first
    field_delta = complex(mx - lx, mz - lz)
    if not 200 <= abs(field_delta) <= 900:
        raise ValueError('The two world anchors should have the reviewed separation.')
    move = road_position() - complex(lx, lz)
    world_to_screen = MESAGOZA_SHIFT / field_delta
    prediction = WIDE_PORTRAIT + move * world_to_screen
    reflected = WIDE_PORTRAIT + move.conjugate() * (MESAGOZA_SHIFT / field_delta.conjugate())
    residual = abs(measured - screen_to_atlas(prediction, aperture, origin, scale))
    mirror_residual = abs(measured - screen_to_atlas(reflected, aperture, origin, scale))
    status = 'qualified_local_world_to_atlas' if residual <= 2. and mirror_residual - residual >= 5. else 'withheld_third_pose_residual'
    return report | {'status': status, 'feature_px_per_world_unit': round(abs(world_to_screen) / scale, 7),
                     'atlas_texels_per_world_unit': round(5 * abs(world_to_screen) / scale, 7),
                     'world_x_degrees_from_atlas_right': round(degrees(atan2(world_to_screen.imag, world_to_screen.real)), 5),
                     'held_pose_error_feature_px': round(residual, 5),
                     'reflected_held_pose_error_feature_px': round(mirror_residual, 5)}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        assert screen_to_atlas(complex(4.5, 7.5), complex(3, 6), 10 + 20j, 3) == 10 + 20j
        assert isclose(abs(complex(-2, 1) / complex(1, 2)), 1.)
        print('Screen pixel-center conversion and similarity scale checks passed.')
    else:
        print(json.dumps(check(), allow_nan=False), flush=True)
