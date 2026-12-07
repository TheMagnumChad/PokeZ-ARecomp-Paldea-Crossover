"""Check one original map tile against the signed Lighthouse pan in memory."""

from time import monotonic

START = monotonic()

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import violet_map_tile_identity as identity
from violet_poco_heightmap import swizzle_tools


pan = identity.prior.pan
np, Image, ImageFilter = pan.np, pan.Image, pan.ImageFilter
descriptor, require = identity.tile_source, identity.require
SOURCE = descriptor.source
JOB = 'paldea-violet-reference-lighthouse-map-tile-identity-01'
CHILD = '964237a8f45d3a13723ebcf345ee9c3aa22e6958e16b7309abe55e4275edf94d'
PROFILE = '8c8d87071c5982a171d2b64f9a239e73c78a86e68a7cb485da135ddfe83eb2c1'
NATIVE = 'ad19623d3f7fa4357cd71957ff3620c744ffe4a244f568f828328e2baef505db'
PATH, KEY = SOURCE.TILES[1]
ROI = (60, 50, 420, 186)
SHIFT, MIN_SIDE, MAX_SIDE = 33, 36, 136


def admission():
    root = SOURCE.PRIVATE / 'runs' / JOB
    slot = json.loads(identity.prior.link.sealed(root / 'profile.json', PROFILE, 16 << 10))
    raw = identity.prior.link.sealed(root / 'child.log', CHILD, 64 << 10)
    child = json.loads(raw.splitlines()[-1])
    out = SOURCE.PRIVATE / 'violet-reference-pack-probe-01/qa/resume-lighthouse-map-tile-identity-01'
    native = json.loads(identity.prior.link.sealed(out / 'receipt.json', NATIVE, 64 << 10))
    require((slot['label'], slot['status'], slot['exit_code']) == (JOB, 'passed', 0)
            and slot['lease_released'] is slot['all_children_exited'] is True
            and child['native_receipt_sha256'] == NATIVE and child['descriptor_source_child_sha256'] == identity.CHILD
            and child['status'] == 'verified_exact_tile_same_recorded_draw' and not child['observer_cap_reached']
            and child['proved_same_draw_tile_bindings'].count({'completed_present': 4759, 'window': 1, 'tile_role': 2,
                'descriptor_set': 0, 'binding': 1, 'fragment_stage_slot': 0}) == 1
            and identity.prior.pan_ok(child['visual']) and native['passed'] is native['source_checkpoint_unchanged'] is True
            and native['bound_sha256']['source_romfs_index'] == SOURCE.INDEX_SHA,
            'The exact native 06_02 sample or signed geography pan changed.')
    return out, native, identity.fingerprints()[1]


def decode_blocks(tiled):
    require(len(tiled) == 155648, 'Expected exactly one tiled BC7 mip.')
    block_address = swizzle_tools()['getAddrBlockLinear']
    blocks = bytearray(75 * 75 * 16)
    for by in range(75):
        for bx in range(75):
            start = block_address(bx, by, 75, 16, 0, 8)
            dest = (by * 75 + bx) * 16
            blocks[dest:dest + 16] = tiled[start:start + 16]
    return Image.frombytes('RGBA', (300, 300), bytes(blocks), 'bcn', (7, 'BC7'))


def original_tile(expected):
    before = SOURCE.stamp(SOURCE.IMAGE)
    require(before[0] == SOURCE.ROMFS_SIZE, 'The exact Violet source size changed.')
    budget = SOURCE._Budget()
    budget.deadline = START + 1.65
    budget.check()
    with SOURCE.IMAGE.open('rb') as stream:
        archive = SOURCE.Archive(SOURCE.IMAGE, stream, budget)
        require((archive.start, archive.end - archive.start) == SOURCE.PACK_EXTENT
                and archive.packs.get(SOURCE.fnv(descriptor.OWNER)) == descriptor.EXTENT,
                'The authenticated tile owner extent changed.')
        _, _, members = archive.read_pack(descriptor.OWNER, maximum_width=descriptor.EXTENT[1])
        require(len(members) <= descriptor.MEMBER_CAP and KEY in members, 'The exact tile catalogue changed.')
        _, raw, reason = descriptor.read_member(archive, descriptor.OWNER, KEY, descriptor.DECODE_CAP)
        require(raw is not None and not reason and set(archive.opened) == {descriptor.OWNER}
                and archive.total_read == descriptor.EXTENT[1], 'The exact single tile member did not decode.')
    record = descriptor.descriptor(raw, Path(PATH).name)
    require(record['first_mip_storage_span_fingerprint'] == {'bytes': 155648, 'sha256': expected.hex()}
            and (record['format'], record['width'], record['height'], record['depth'], record['layers'], record['mips'],
                 record['stored_tile_mode'], record['stored_block_height_log2']) == (0x2001, 300, 300, 1, 1, 1, 0, 3),
            'The exact 06_02 texture changed.')
    pointer, = unpack_from('<Q', raw, 0x28)
    header, = unpack_from('<Q', raw, pointer)
    levels, = unpack_from('<Q', raw, header + 0x70)
    start, = unpack_from('<Q', raw, levels)
    mip = memoryview(raw)[start:start + 155648]
    require(sha256(mip).digest() == expected and SOURCE.stamp(SOURCE.IMAGE) == before,
            'The sealed original storage range changed.')
    return decode_blocks(mip)


def highpass(image):
    light = image.convert('L').filter(ImageFilter.GaussianBlur(.7))
    return np.asarray(light, dtype='f8') - np.asarray(light.filter(ImageFilter.GaussianBlur(3)), dtype='f8')


def half(a):
    return a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).mean(axis=(1, 3))


def patches(side):
    span, inset = side // 3, side // 8
    a, b = (slice(start, start + span) for start in (inset, side - inset - span))
    return ((a, a), (a, b), (b, a), (b, b))


def sweep(ground, valid, tile):
    mask, base = half(valid.astype('f8')) >= .75, half(ground)
    h, w = base.shape
    spectra = [np.fft.rfft2(x) for x in (mask, mask * base, mask * base**2)]
    maps = []
    axes = (-2, -1)
    for side in range(MIN_SIDE // 2, MAX_SIDE // 2 + 1):
        pixels = half(highpass(tile.resize((2 * side, 2 * side), Image.Resampling.BILINEAR)))
        three = np.zeros_like(pixels)
        for patch in patches(side)[:3]:
            three[patch] = 1
        pattern = np.fft.rfft2(pixels * three, s=(h, w), axes=axes).conj()
        area = np.fft.rfft2(three, s=(h, w), axes=axes).conj()
        square = np.fft.rfft2(pixels**2 * three, s=(h, w), axes=axes).conj()

        def corr(f, template):
            return np.fft.irfft2(spectra[f] * template, s=(h, w), axes=axes)[:h - side + 1, :w - side + 1]

        count = np.maximum(corr(0, area), 1)
        a, b = corr(1, area), corr(0, pattern)
        va, vb = corr(2, area) - a*a/count, corr(0, square) - b*b/count
        score = (corr(1, pattern) - a*b/count) / np.sqrt(np.maximum(1., va*vb))
        maps.append(np.where((count >= .72 * three.sum()) & (va > count) & (vb > count), score, -1.))
    return maps


def compare(frames, tile):
    x1, y1, x2, y2 = ROI
    a, b, c = frames
    crops = (a[y1:y2, x1:x2], b[y1 + SHIFT:y2 + SHIFT, x1:x2], c[y1 + SHIFT:y2 + SHIFT, x1:x2])
    ground, past, settle = crops
    valid = (np.abs(ground - past) <= 4) & (np.abs(past - settle) <= 4)
    valid[:, :51] = False  # The fixed left controls cross the geography aperture.
    valid[36:104, 161:200] = False  # Center cursor, nearby portrait and their registered locations.
    maps = sweep(ground, valid, tile)
    top, coarse, y, x = max((float(m[i]), s, *i) for s, m in enumerate(maps, MIN_SIDE // 2)
                            if m.size for i in (np.unravel_index(m.argmax(), m.shape),))
    if top < .80:
        return {'status': 'withheld_no_coarse_tile_match'}
    for scale, m in enumerate(maps, MIN_SIDE // 2):
        if abs(scale - coarse) <= 2:
            m[max(0, y-2):y+3, max(0, x-2):x+3] = -1
    gap = top - max(float(m.max()) for m in maps if m.size)
    if gap < .08:
        return {'status': 'withheld_ambiguous_tile_match', 'coarse_peak_gap': round(gap, 4)}

    def scores(raster, template, px, py, n, holdout=True):
        view = raster[py:py+n, px:px+n]
        mask = valid[py:py+n, px:px+n]
        output = []
        for patch in patches(n)[:4 if holdout else 3]:
            keep = mask[patch]
            observed, expected = view[patch][keep], template[patch][keep]
            output.append(pan.ncc(observed, expected) if keep.sum() >= .72 * keep.size and expected.std() >= 1. else -1.)
        return output

    candidates = []
    for side in range(max(MIN_SIDE, 2 * coarse - 2), min(MAX_SIDE, 2 * coarse + 2) + 1):
        template = highpass(tile.resize((side, side), Image.Resampling.BILINEAR))
        for py in range(max(0, 2*y-2), min(ground.shape[0]-side, 2*y+2) + 1):
            for px in range(max(0, 2*x-2), min(ground.shape[1]-side, 2*x+2) + 1):
                values = scores(ground, template, px, py, side, holdout=False)
                candidates.append((sum(values) / 3, px, py, side, template))
    if not candidates:
        return {'status': 'withheld_tile_fit_clipped'}
    _, x, y, side, template = max(candidates, key=lambda row: row[0])
    results = [scores(image, template, x, y, side) for image in crops]
    fixed = scores(b[y1:y2, x1:x2], template, x, y, side)
    advantage = np.median(results[1]) - np.median(fixed)
    if any(min(v) < .85 or np.median(v) < .90 for v in results) or advantage < .15:
        return {'status': 'withheld_tile_holdout_or_motion'}
    return {'status': 'verified_in_bounded_axis_aligned_tile_model', 'pre_pan_capture_xy': [x1+x, y1+y],
            'projected_side_capture_pixels': side, 'post_pan_capture_xy': [x1+x, y1+y+SHIFT],
            'median_patch_ncc_by_capture': [round(float(np.median(v)), 4) for v in results],
            'held_out_patch_ncc_by_capture': [round(v[-1], 4) for v in results],
            'coarse_peak_gap': round(gap, 4), 'shift_over_fixed_ncc_advantage': round(float(advantage), 4)}


def self_test():
    admission()
    assert decode_blocks(bytes(155648)).size == (300, 300)
    rng = np.random.default_rng(9)
    tile = Image.fromarray(rng.integers(0, 256, (32, 32), dtype='u1')).resize((300, 300))
    a = Image.new('L', (480, 270), 100)
    a.paste(tile.resize((62, 62), Image.Resampling.BILINEAR), (125, 70))
    b = Image.new('L', a.size, 100)
    b.paste(a, (0, SHIFT))
    start = monotonic()
    check = compare(tuple(map(highpass, (a, b, b))), tile)
    elapsed = monotonic()-start
    assert check['status'] == 'verified_in_bounded_axis_aligned_tile_model' and check['pre_pan_capture_xy'] == [125, 70]
    assert check['projected_side_capture_pixels'] == 62 and min(check['held_out_patch_ncc_by_capture']) > .98
    a.paste(tile.resize((62, 62), Image.Resampling.BILINEAR), (295, 70))
    b.paste(a, (0, SHIFT))
    assert compare(tuple(map(highpass, (a, b, b))), tile)['status'] == 'withheld_ambiguous_tile_match'
    print(f'Sealed metadata, in-memory BC7 API, held-out +33 tile and duplicate refusal passed. Single synthetic match seconds {elapsed:.3f}.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    if cli.parse_args().self_test:
        self_test()
    else:
        out, receipt, digest = admission()
        tile = original_tile(digest)
        result = compare(tuple(pan.image(out, receipt, frame) for frame in (4980, 5280, 5580)), tile)
        require(monotonic() - START < 1.70, 'Bounded tile placement analysis exceeded its time limit.')
        print(json.dumps({'tile_role': '06_02', 'live_tile_child_sha256': CHILD, 'native_receipt_sha256': NATIVE,
                          'native_uv_or_world_grid_verified': False, 'raw_image_or_texture_output': False,
                          **result}, allow_nan=False), flush=True)
