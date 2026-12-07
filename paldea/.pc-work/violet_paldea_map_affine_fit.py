"""Fit a numeric terrain atlas to a signed map aperture using retained files only."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from math import ceil, floor

import numpy as np
from PIL import Image

import violet_lighthouse_map_atlas_signatures as signatures
import violet_lighthouse_map_tile_placement as placement
from violet_poco_field_present_trace import sealed


JOB = 'paldea-violet-lighthouse-map-atlas-signatures-01'
CHILD = '3090c7a2b1e0cdf09594ccd975819fbbda4120d019a951f459cec355eda5e7d8'
PROFILE = '5093e6691e8c33d18289423600d683d116b2eddb009978277514e6b9966d4679'
APERTURE = (106, 52, 386, 192)
HEIGHTS = tuple(sorted(set(np.rint(np.geomspace(28, 286, 43)).astype(int))))
UNQUALIFIED = -2.0


def load_atlas():
    prior = signatures.grid.closed_report(JOB, CHILD, PROFILE)
    manifest = json.loads(sealed(signatures.OUTPUT / 'manifest.json', 8 << 10, prior['manifest_sha256']))
    encoded = sealed(signatures.OUTPUT / 'features.npy', 4 << 20, prior['feature_npy_sha256'])
    data = np.load(BytesIO(encoded), allow_pickle=False)
    if (manifest['kind'] != 'violet_lighthouse_atlas_numeric_registration_signature'
            or data.shape != (3, 600, 600) or data.dtype != np.dtype('<i2') or manifest['npy_bytes'] != len(encoded)
            or np.count_nonzero(data[0] != signatures.INVALID) != manifest['valid_feature_pixels']
            or manifest['npy_sha256'] != sha256(encoded).hexdigest()):
        raise ValueError('The exact private numeric atlas changed.')
    return data[0], prior['feature_npy_sha256']


def frame(root, receipt, number):
    name = f'f{number:05}.png'
    data = sealed(root / 'frames' / name, 8 << 20, receipt['frame_sha256'][name])
    with Image.open(BytesIO(data)) as image:
        if image.size != (480, 270):
            raise ValueError('Expected the signed 480 by 270 map capture.')
        return image.convert('L')


def template(image, height, shift=(0., 0.)):
    x0, y0, x1, y1 = APERTURE
    sx, sy = shift
    shape = (2 * height, height)
    cropped = image.transform(shape, Image.Transform.EXTENT, (x0 + sx, y0 + sy, x1 + sx, y1 + sy),
                              resample=Image.Resampling.BILINEAR)
    x = x0 + sx + (np.arange(shape[0]) + .5) * (x1 - x0) / shape[0]
    y = y0 + sy + (np.arange(shape[1]) + .5) * (y1 - y0) / shape[1]
    outside_controls = (x[None, :] >= 111) & (x[None, :] < 408) & (y[:, None] >= 50) & (y[:, None] < 220)
    center = (216 <= x[None, :]) & (x[None, :] <= 264) & (100 <= y[:, None]) & (y[:, None] <= 171)
    return signatures.features(np.asarray(cropped, dtype=np.uint8), outside_controls & ~center)[0]


def spectra(data):
    valid = data != signatures.INVALID
    values = np.where(valid, data, 0).astype(np.float64)
    return tuple(np.fft.rfft2(field) for field in (valid, values, values * values))


def search(canvas_spectrum, canvas_shape, sample):
    valid = sample != signatures.INVALID
    values = np.where(valid, sample, 0).astype(np.float64)
    h, w = sample.shape
    H, W = canvas_shape
    masks = [np.fft.rfft2(value, s=canvas_shape, axes=(0, 1)).conj() for value in (valid, values, values * values)]

    def cross(a, b):
        return np.fft.irfft2(canvas_spectrum[a] * masks[b], s=canvas_shape, axes=(0, 1))[:H - h + 1, :W - w + 1]

    overlap = cross(0, 0)
    count = np.maximum(overlap, 1.)
    x, y = cross(1, 0), cross(0, 1)
    var_x, var_y = cross(2, 0) - x*x/count, cross(0, 2) - y*y/count
    score = (cross(1, 1) - x*y/count) / np.sqrt(np.maximum(1., var_x*var_y))
    return np.where((overlap >= max(120, valid.sum() * .85)) & (var_x >= count) & (var_y >= count), score, UNQUALIFIED)


def score(canvas, sample, x, y):
    h, w = sample.shape
    if not (0 <= x <= canvas.shape[1] - w and 0 <= y <= canvas.shape[0] - h):
        return UNQUALIFIED
    left, top = floor(x), floor(y)
    base = canvas[top:top+h, left:left+w]
    allowed = base != signatures.INVALID
    data = base.astype(np.float32) * ((1. - (x-left)) * (1. - (y-top)))
    for dx, dy, weight in ((1, 0, (x-left)*(1-y+top)), (0, 1, (1-x+left)*(y-top)), (1, 1, (x-left)*(y-top))):
        if weight > 0.:
            corner = canvas[top+dy:top+dy+h, left+dx:left+dx+w]
            allowed &= corner != signatures.INVALID
            data += corner * weight
    intended = sample != signatures.INVALID
    valid = intended & allowed
    if valid.sum() < max(120, .85 * intended.sum()):
        return UNQUALIFIED
    return placement.pan.ncc(data[valid].astype(np.float64), sample[valid].astype(np.float64))


def candidates(atlas, picture):
    images = [np.rot90(view, turn) for view in (atlas, np.fliplr(atlas)) for turn in range(4)]
    trials = {h: template(picture, h) for h in HEIGHTS}
    peaks = []
    for index, canvas in enumerate(images):
        ft = spectra(canvas)
        for h, sample in trials.items():
            result = search(ft, canvas.shape, sample)
            for _ in range(2):
                y, x = np.unravel_index(int(result.argmax()), result.shape)
                peak = float(result[y, x])
                if peak == UNQUALIFIED:
                    break
                peaks.append((peak, index, int(x), int(y), h))
                result[max(0, y-18):y+19, max(0, x-18):x+19] = UNQUALIFIED
    if not peaks:
        return images, []
    ranked = sorted(peaks, reverse=True)
    return images, ranked


def refine(canvas, picture, peak):
    _, orient, x, y, h = peak
    best = peak
    limit = ceil(.04 * h)
    for height in range(max(HEIGHTS[0], h-limit), min(HEIGHTS[-1], h+limit) + 1):
        sample = template(picture, height)
        cx = x + h - height
        cy = y + (h - height) / 2
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                best = max(best, (score(canvas, sample, cx+dx, cy+dy), orient, cx+dx, cy+dy, height))
    h = best[4]
    sample = template(picture, h)
    for step in (.5, .25, .125):
        x, y = best[2:4]
        for dx in (-step, 0., step):
            for dy in (-step, 0., step):
                best = max(best, (score(canvas, sample, x+dx, y+dy), orient, x+dx, y+dy, h))
    return best


def fit():
    atlas, digest = load_atlas()
    root, receipt, _ = placement.admission()
    before = frame(root, receipt, 4980)
    images, peaks = candidates(atlas, before)
    report = {'kind': 'violet_paldea_atlas_local_capture_fit', 'signature_sha256': digest,
              'fit_receipt_sha256': placement.NATIVE, 'frame_used_for_fit': 4980,
              'orientation_count': len(images), 'trial_scale_count': len(HEIGHTS),
              'tested_screen_px_per_tile': [round(8400 / HEIGHTS[-1], 3), round(8400 / HEIGHTS[0], 3)],
              'world_projection_verified': False, 'raw_image_output_bytes': 0}
    if not peaks:
        return report | {'status': 'withheld_no_qualified_source_overlap'}
    coarse = peaks[0]
    top, orient, x, y, h = refine(images[coarse[1]], before, coarse)
    margin = top - UNQUALIFIED
    for alternate in peaks[1:]:
        _, i, px, py, ph = alternate
        separation = max(abs(x + h - px - ph), abs(y + h / 2 - py - ph / 2))
        if i != orient or separation > 18 or abs(h - ph) > .12 * h:
            margin = top - refine(images[i], before, alternate)[0]
            break
    report.update(coarse_correlation=round(coarse[0], 5), leading_correlation=round(top, 5),
                  competing_peak_margin=round(margin, 5))
    if margin < .08:
        return report | {'status': 'withheld_no_unique_fit'}

    canvas = images[orient]
    held = []
    for present in (5280, 5580):
        after = template(frame(root, receipt, present), h, (0., 33.))
        fixed = score(canvas, after, x, y + 33 * h / 140)
        expected = score(canvas, after, x, y)
        held.append({'present': present, 'pan_correlation': round(expected, 5), 'fixed_correlation': round(fixed, 5)})
    report['held_lighthouse_pan_fit'] = held
    _, _, _, mesagoza_receipt = placement.pan.evidence()
    mesagoza = root.parent / 'bedroom-route-supplied-main-academy-map-01'
    independent = template(frame(mesagoza, mesagoza_receipt, 9780), h, (24.633, 68.983))
    independent_score = score(canvas, independent, x, y)
    report['held_mesagoza_geography_correlation'] = round(independent_score, 5)
    if any(row['pan_correlation'] < .60 or row['pan_correlation'] - row['fixed_correlation'] < .12 for row in held):
        return report | {'status': 'withheld_held_pan_did_not_reproduce'}
    if independent_score < .60:
        return report | {'status': 'withheld_independent_geography_did_not_reproduce'}
    if top < .65:
        return report | {'status': 'withheld_initial_fit_below_bound'}
    return report | {'status': 'qualified_local_numeric_atlas_to_native_aperture', 'orientation': orient,
                     'atlas_feature_start_xy': [x, y], 'screen_px_per_atlas_feature': 140 / h,
                     'screen_crop_origin_xy': list(APERTURE[:2])}


def self_test():
    grid = np.random.default_rng(535).integers(-20, 21, size=(90, 90), dtype=np.int16)
    part = (3 * grid[21:41, 35:62] + 10).astype(np.int16)
    part[:4] = signatures.INVALID
    found = search(spectra(grid), grid.shape, part)
    assert np.unravel_index(found.argmax(), found.shape) == (21, 35)
    assert abs(float(found.max()) - 1.) < 1e-10 and score(grid, part, 35, 21) > .99999
    assert score(grid, part, -1, 21) == UNQUALIFIED and abs(score(grid, part, 35, 36)) < .25
    print('Masked scale and offset invariant search, exact location and wrong-pan controls passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(fit(), allow_nan=False), flush=True)
