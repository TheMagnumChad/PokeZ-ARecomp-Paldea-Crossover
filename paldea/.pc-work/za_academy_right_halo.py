"""Prepare the Academy wall's sole baked LightMap for a private right-halo comparison."""

from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import _Budget
from violet_scene_academy_render_closure import material_bindings
from za_academy_arch_emission import TRMTR_BYTES
from za_academy_arch_hdr import BC6_FORMAT, LAYERS, RGBA, RGBA_BYTES, SIDE, SOURCE_BYTES, attenuate, linear_blocks, require
from za_academy_arch_hdr_mount import FORMAT, rebuild
from za_academy_marked_lightmaps import ALIASES, BYTES, MATERIAL, PREFIX, QA, RUN as BASE, rename_embedded, sealed, unsigned_bc6h
from za_academy_white_landing_hdr import DECODER, DECODER_BYTES, DECODER_SHA, relocate_decoder
from za_native_station_profile_diff import bounded_bytes


RUN = 'paldea-launcher-acad-halo-01'
SOFT_RUN = 'paldea-launcher-acad-soft-01'
BASE_SHA = '5268855fe7989eabf50dd7aa7234b846179fc21273b8e36324d11a423891c26f'
MATERIAL_SHA = '63b7a020cd1b8a0159662fb2747441a592eebb6d9ff2e626bb27f06494a05cf3'
LIGHTMAP = f'{PREFIX}_lmg13_lgt.bntx'
CONSUMER = 'a_sch_entrance01_wall01_lmg13'
SOURCE_SHA = '1c099280200769659c0647974235f3c1dd644e28621e6dd23a4c6b3afc9649c7'
LINEAR_SHA = '8106cb706b92f0ebde0a1ade9a3574e3c0cb7abdff781b7f08e3e5ac58b72f30'
GAIN = .68
SOFT_KNEE = .38


def soften_wall(raw):
    import numpy as np

    require(len(raw) > 0 and len(raw) % RGBA.size == 0, 'The wall LightMap needs complete half-float texels')
    pixels = np.frombuffer(raw, dtype='<f2').reshape(-1, 4)
    require(np.isfinite(pixels).all() and (pixels[:, :3] >= 0).all(),
            'The wall LightMap needs finite unsigned half-float texels')
    rgb = pixels[:, :3].astype(np.float32)
    luminance = rgb @ np.array((.2126, .7152, .0722), dtype=np.float32)
    highlights = luminance > SOFT_KNEE
    excess = luminance[highlights] - SOFT_KNEE
    compressed = SOFT_KNEE + excess / (1 + 4.5 * excess)
    output = pixels.copy()
    output[highlights, :3] = rgb[highlights] * (compressed / luminance[highlights])[:, None]
    candidate = output.tobytes()
    require(candidate[6::8] == raw[6::8] and candidate[7::8] == raw[7::8],
            'The wall alpha changed during highlight rolloff')
    return candidate


def source():
    baseline = QA / BASE
    receipt = bounded_bytes(baseline / 'receipt.json', 128 << 10)
    require(sha256(receipt).hexdigest() == BASE_SHA, 'The released dual-mark Academy receipt changed')
    record = json.loads(receipt)
    aliases = record['added_renderer_readback']
    require(record['status'] == 'passed' and record['exit_code'] == 0
            and record['same_complete_save_and_party'] is True and record['academy_area_retained'] == 'p1_acad'
            and record['full_academy_delivery_count'] == 409 and record['mounted_and_rechecked_file_count'] == 880
            and aliases.keys() == set(ALIASES) and all(row['complete_native_read_range'] for row in aliases.values()),
            'The left and right accepted trim LightMaps did not both load completely')
    mounted = baseline / 'data/za/mods/paldea-world/romfs'
    material = sealed(mounted / MATERIAL, TRMTR_BYTES, MATERIAL_SHA)
    rows, refused, count = material_bindings(material, _Budget())
    leaf = PurePosixPath(LIGHTMAP).name
    require(not refused and count == 84
            and [(row['material'], row['role'], row['slot']) for row in rows if row['literal'] == leaf]
                == [(CONSUMER, 'LightMap', 1)], 'The exact wall LightMap needs one verified material consumer')
    return sealed(mounted / LIGHTMAP, SOURCE_BYTES, SOURCE_SHA)


def decode(run_dir, blocks):
    exe_bytes = relocate_decoder(bounded_bytes(DECODER, DECODER_BYTES))
    scratch = run_dir / 'right-halo-warp'
    scratch.mkdir(exist_ok=False)
    require(scratch.resolve(strict=True) == scratch, 'The new private WARP directory redirected')
    exe, packed, output = (scratch / name for name in (DECODER.name, 'arch-lightmap.bc6h', 'arch-lightmap-orig.rgba16f'))
    for path, raw in ((exe, exe_bytes), (packed, blocks)):
        with path.open('xb') as stream:
            stream.write(raw)
    result = subprocess.run([str(exe), '--decode'], cwd=scratch, timeout=35, check=True, capture_output=True,
                            text=True, stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    meta = json.loads(result.stdout)
    hdr = meta.get('hdr_rgb_samples')
    require((meta.get('width'), meta.get('height'), meta.get('layers'), meta.get('exact_rgba16f_bytes'))
            == (SIDE, SIDE, LAYERS, RGBA_BYTES) and isinstance(hdr, list) and len(hdr) == LAYERS
            and all(type(count) is int and 0 <= count <= SIDE * SIDE * 3 for count in hdr)
            and set(scratch.iterdir()) == {exe, packed, output}
            and bounded_bytes(exe, DECODER_BYTES) == exe_bytes and bounded_bytes(packed, len(blocks)) == blocks,
            'The exact private WARP readback or its inputs changed')
    return bounded_bytes(output, RGBA_BYTES), tuple(hdr)


def encode(original, linear, hdr, *, soft=False):
    gained, proof = attenuate(linear, gain=GAIN)
    require(proof['per_layer_original_hdr_rgb_count'] == hdr and proof['original_alpha_exact'],
            'WARP HDR counts or original alpha did not agree with its decoded layers')
    if soft:
        gained = soften_wall(gained)
    output = rebuild(original, gained, source_sha=SOURCE_SHA, gained_sha=sha256(gained).hexdigest())
    require(len(output) == BYTES and rename_embedded(output, LIGHTMAP, LIGHTMAP) == output,
            'The wall retained LightMap extent or embedded identity changed')
    return output, {'logical_path': LIGHTMAP, 'consumer': CONSUMER, 'baseline_receipt_sha256': BASE_SHA,
                    'source_sha256': SOURCE_SHA, 'source_linear_blocks_sha256': LINEAR_SHA, 'decoder_sha256': DECODER_SHA,
                    'candidate_sha256': sha256(output).hexdigest(), 'candidate_bytes': len(output),
                    'source_format': f'0x{BC6_FORMAT:04x}', 'native_format': f'0x{FORMAT:04x}',
                    'linear_rgb_gain': GAIN, 'original_alpha_preserved': True, 'layers': LAYERS,
                    'embedded_identity_preserved': True, **({'highlight_knee': SOFT_KNEE} if soft else {})}


def prepare(run_dir):
    run_dir = Path(run_dir)
    require(run_dir in (QA / RUN, QA / SOFT_RUN) and run_dir.resolve(strict=True) == run_dir and run_dir.is_dir()
            and not (run_dir / 'receipt.json').exists(), 'Expected the fresh dedicated private Academy right-halo run')
    unsigned_bc6h()
    original = source()
    blocks, proof = linear_blocks(original, source_sha=SOURCE_SHA)
    require(proof['linear_blocks_sha256'] == LINEAR_SHA, 'The exact original wall BC6H layers changed')
    return encode(original, *decode(run_dir, blocks), soft=run_dir.name == SOFT_RUN)


def compare_room(paths, frames, reference, receipt):
    from io import BytesIO

    import numpy as np
    from PIL import Image

    from za_academy_lobby_hdr_review import SIZE, stats
    from za_native_station_profile_diff import MAX_FRAME_BYTES

    regions = {'left_brick': (363, 397, 442, 500), 'right_sconce_wall': (1418, 286, 1586, 520),
               'marble': (200, 705, 420, 745), 'bookshelf': (2032, 272, 2336, 672),
               'mosaic': (577, 957, 1296, 1361)}

    def measure(path, pin=None):
        raw = bounded_bytes(path, MAX_FRAME_BYTES)
        require(pin is None or sha256(raw).hexdigest() == pin, 'The sealed full-room reference changed')
        with Image.open(BytesIO(raw), formats=('PNG',)) as png:
            require(png.size == SIZE, 'The exact lobby comparison resolution changed')
            panel = png.convert('RGB')
            result = {}
            for name, box in regions.items():
                region = panel.crop(box)
                rgb = np.asarray(region, dtype=np.int16).reshape(-1, 3)
                result[name] = stats(np.asarray(region.convert('L'))) | {
                    'mean_rgb_chroma': float(np.ptp(rgb, axis=1).mean())}
                if name == 'mosaic':
                    r, g, b = rgb.T
                    groups = {'warm': (r > 140) & (r - b > 50) & (r - g > 9),
                              'slate': (b - r > 10) & (50 < b) & (b < 205) & (g > 45)}
                    result[name]['tile_rgb_medians'] = {
                        tone: np.median(rgb[mask], axis=0).tolist() for tone, mask in groups.items() if mask.any()}
            return result

    return {str(n): {'before': measure(reference / 'build/frames' / f'frame_{n:05}.png', receipt['frame_sha256'][str(n)]),
                     'after': measure(path)} for n, path in zip(frames, paths, strict=True) if n in (2860, 3060)}


def self_test():
    from za_academy_arch_hdr import attenuate_layer

    original = RGBA.pack(.25, 2., 4., 1.)
    gained, hdr = attenuate_layer(original, gain=GAIN)
    assert gained == RGBA.pack(.17, 1.36, 2.72, 1.) and gained[6:] == original[6:] and hdr == 2
    dim, bright = RGBA.pack(.2, .1, .3, 1.), RGBA.pack(1.2, .9, .7, 1.)
    adjusted = soften_wall(dim + bright)
    assert adjusted[:8] == dim and adjusted[14:] == bright[6:]
    assert .50 < RGBA.unpack(adjusted[8:])[1] < .53
    try:
        attenuate_layer(RGBA.pack(.25, 2., 4., .5), gain=GAIN)
    except ValueError:
        pass
    else:
        raise AssertionError('Accepted invalid original alpha for the unsigned BC6H layers')


if __name__ == '__main__':
    self_test()
    print('Right-halo linear gain and alpha guards passed.')
