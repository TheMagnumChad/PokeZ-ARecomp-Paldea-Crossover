"""Prepare exact Academy-local floor albedos and compare the native lobby captures."""

from hashlib import sha256
from io import BytesIO
from pathlib import PurePosixPath

import numpy as np
from PIL import Image

from za_academy_lobby_hdr_review import CROPS, SIZE, alignment, compare, crop, stats
from za_academy_lobby_light import BASE_FRAMES, require
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_profile_diff import MAX_FRAME_BYTES, bounded_bytes
from za_paldea_world_qa import (LAUNCHER_HDR_DATA, LAUNCHER_HDR_RUN, LAUNCHER_LANDING_DATA, LAUNCHER_LANDING_RUN,
                               LAUNCHER_LIGHT_DATA, LAUNCHER_LIGHT_RUN, LAUNCHER_PALETTE_VIEW_DATA, LAYER, sealed_receipt)


SOURCE_JOB = 'paldea-unified-za-academy-floor-surface-02'
SOURCE_SHA = '13a1cf42e1221135a9639088b2699742b6bbca4e5894611dabe94b52852fae37'
ALBEDO_JOB = 'paldea-unified-za-academy-floor-albedo-01'
ALBEDO_SHA = '0bceadc1488a7760d99730682bd919d61889fe3072ff7fd344a8938a6249841f'
HDR_LAUNCHER_SHA = 'cabb6c347e0df01064101595a1f6f1a529b99c6b64ba8236b569e9699fc772f1'
FLOOR_LAUNCHER_SHA = '9efb90c87782df21e6e9e489c302ecae676c6de7f05d200d58ba770627b47abc'
LANDING_LAUNCHER_SHA = '447f95ebae1be348786371e221f1a13d1fa7b98d015acd3089e828de365fa271'
FLOOR_BYTES = 356_464
FLOORS = tuple(f'field/model/p1/acad/a_sch_entrance01_floor0{n}_alb.bntx' for n in range(1, 4))
LANDING_LIGHT = 'field/model/p1/acad/a_sch_entrance01_lmg04_lgt.bntx'
LANDING_SOURCE_SHA = 'bfd9b77ef70cc438d95ba1f5b1bfbce9303710de4ac6f9d1bddf478d92856cdd'
PALETTE_WALL = 'field/model/p1/acad/a_sch_entrance01_wall01_alb.bntx'
PALETTE_WALL_SHA = '9775328c79c1cabb20c7b5702bdf1b541e58344e367eb30fe9357aa8508108ac'
STAIR = 'field/model/p1/acad/a_sch_entrance01_stair01_alb.bntx'
STAIR_SHA = 'e67d05980dae1ab88d81f3f96ff120138681f79937398f3ca5e0d2ad654bee4b'
PALETTE_VIEW_SHA = 'c1317518133b711ea248b5b9ba8564103c735d245f8edd5988779fb06b434c53'
STAIR_CROPS = {'stair': (928, 344, 1096, 704), 'bookshelf': (2032, 272, 2336, 672)}
FLOOR_CROPS = CROPS | {'white_landing': (190, 695, 410, 735), 'white_landing_wide': (60, 700, 455, 750),
                       'white_landing_highlights': (35, 733, 185, 773)}
COLOR_CROPS = {'brick': (1450, 340, 1590, 520), 'patterned_tiles': CROPS['floor'], 'door': CROPS['door_control'],
               'white_landing': FLOOR_CROPS['white_landing_wide']}


def original_floor_hashes():
    source = released_report(SOURCE_JOB, SOURCE_SHA)
    require(source['kind'] == 'academy_floor_part_caps_and_basecolor_gain'
            and {row['path'] for row in source['albedos'].values()} == set(FLOORS)
            and all(row['unique_mesh_material_consumer'] is True and row['verified_srgb_codec'] == 'BC7_SRGB'
                    and row['mips'] == 10 for row in source['albedos'].values()),
            'Expected the three sealed single-consumer Academy floor albedos')
    return {row['path']: row['sha256'] for row in source['albedos'].values()}


def floor_candidate():
    from za_academy_floor_albedo import adjust

    originals = original_floor_hashes()
    preflight = released_report(ALBEDO_JOB, ALBEDO_SHA)
    require(preflight['kind'] == 'academy_three_floor_albedos_rgb_gain_preflight'
            and preflight['source_report_sha256'] == SOURCE_SHA and preflight['textures'].keys() == originals.keys(),
            'The exact Academy floor texture preflight changed')
    floor = {}
    for asset, digest in originals.items():
        path = LAUNCHER_HDR_DATA / LAYER / PurePosixPath(asset)
        raw = bounded_bytes(path, FLOOR_BYTES)
        require((len(raw), sha256(raw).hexdigest()) == (FLOOR_BYTES, digest), 'The original floor albedo changed')
        result, proof = adjust(raw, asset)
        require(proof == preflight['textures'][asset] and proof['alpha_unchanged'] is True
                and proof['linear_rgb_gain'] == .75 and proof['all_mips_preserved'] == 10
                and (len(result), sha256(result).hexdigest()) == (proof['candidate_bytes'], proof['candidate_sha256']),
                'The exact prepared albedo or its verified alpha and mip properties changed')
        floor[asset] = result
    return floor


def accepted_landing():
    receipt = sealed_receipt(LAUNCHER_LANDING_RUN, LANDING_LAUNCHER_SHA)
    lighting = receipt['academy_floor_lighting']
    proof = lighting['white_landing_lightmap']
    raw = bounded_bytes(LAUNCHER_LANDING_DATA / LAYER / LANDING_LIGHT, 4_198_504)
    require(receipt['status'] == 'passed' and receipt['full_academy_delivery_count'] == 407
            and lighting['landing_darkened_in_both_matched_frames'] is True
            and (proof['logical_path'], proof['source_sha256']) == (LANDING_LIGHT, LANDING_SOURCE_SHA)
            and (len(raw), sha256(raw).hexdigest()) == (proof['candidate_bytes'], proof['candidate_sha256'])
            and lighting['mounted_texture_sha256'][LANDING_LIGHT] == proof['candidate_sha256'],
            'The accepted white landing LightMap or its native receipt changed')
    return raw


def stair_candidate():
    from probe_world_resources import _Budget
    from violet_scene_academy_render_closure import material_bindings
    from za_academy_arch_emission import TRMTR, TRMTR_BYTES, TRMTR_SHA
    from za_academy_floor_albedo import authority, convert

    leaf = PurePosixPath(STAIR).name
    root = LAUNCHER_PALETTE_VIEW_DATA / LAYER
    raw = bounded_bytes(root / STAIR, FLOOR_BYTES)
    material = bounded_bytes(root / PurePosixPath(STAIR).with_name(TRMTR), TRMTR_BYTES)
    require((len(raw), sha256(raw).hexdigest()) == (FLOOR_BYTES, STAIR_SHA)
            and sha256(material).hexdigest() == TRMTR_SHA, 'The verified Academy stair material changed')
    bindings, refused, count = material_bindings(material, _Budget())
    require(count == 84 and not refused
            and [(row['material'], row['role']) for row in bindings if row['literal'] == leaf]
            == [('a_sch_entrance01_stair01_lmg14', 'BaseColorMap')],
            'Expected a single exact consumer of the stair albedo')
    return convert(raw, leaf, authority(), gain=.80)


def gray(path, expected=None, *, size=SIZE):
    raw = bounded_bytes(path, MAX_FRAME_BYTES)
    require(expected is None or sha256(raw).hexdigest() == expected, 'The accepted native reference frame changed')
    with Image.open(BytesIO(raw), formats=('PNG',)) as image:
        require(image.size == size, 'The native Academy frame size changed')
        return np.asarray(image.convert('L'))


def sizable_floor_reduction(result):
    if not result['alignment_qualified']:
        return False
    floor = result['crops']['floor']
    return floor['mean']['delta'] <= -12 and floor['p95']['delta'] <= -12


def chroma(path):
    with Image.open(path, formats=('PNG',)) as image:
        require(image.size == SIZE, 'The native Academy frame size changed')
        rgb = np.asarray(image.convert('RGB'))
    return {name: float(np.ptp(crop(rgb, box), axis=2).mean()) for name, box in COLOR_CROPS.items()}


def compare_wide(paths, frames, reference, receipt_sha, boxes):
    prior = sealed_receipt(reference.parents[1].name, receipt_sha)
    require(prior['status'] == 'passed' and prior['same_complete_save_and_party'] is True,
            'The exact palette view receipt changed')
    matches = {}
    for n, path in zip(frames, paths, strict=True):
        if n not in (2860, 3060):
            continue
        ref = reference / 'build/frames' / f'frame_{n:05}.png'
        before = gray(ref, prior['frame_sha256'][str(n)])
        after = gray(path)
        score, shifted = alignment(before, after, STAIR_CROPS['bookshelf'])
        require(score >= .90 and score >= shifted + .002, 'The two Academy camera views do not match')
        matches[str(n)] = {name: {'before': stats(crop(before, box)), 'after': stats(crop(after, box))}
                           for name, box in boxes.items()}
    require(set(matches) == {'2860', '3060'}, 'Both exact wide Academy views are required')
    return {'baseline_receipt_sha256': receipt_sha, 'matches': matches}


def compare_stair(paths, frames):
    return compare_wide(paths, frames, LAUNCHER_PALETTE_VIEW_DATA, PALETTE_VIEW_SHA, STAIR_CROPS)


def compare_floor(paths, frames, *, baseline=LAUNCHER_HDR_RUN, palette=False):
    require(tuple(frames) == tuple(BASE_FRAMES), 'Expected the exact Academy comparison frames')
    data, digest = {LAUNCHER_HDR_RUN: (LAUNCHER_HDR_DATA, HDR_LAUNCHER_SHA),
                    LAUNCHER_LIGHT_RUN: (LAUNCHER_LIGHT_DATA, FLOOR_LAUNCHER_SHA),
                    LAUNCHER_LANDING_RUN: (LAUNCHER_LANDING_DATA, LANDING_LAUNCHER_SHA)}[baseline]
    before = sealed_receipt(baseline, digest)
    require(before['status'] == 'passed' and before['full_academy_delivery_count'] == 407
            and before['same_complete_save_and_party'] is True, 'The accepted native Academy reference changed')
    metrics = {}
    for n, path in zip(frames, paths, strict=True):
        reference = data / 'build/frames' / f'frame_{n:05d}.png'
        measured = compare(gray(reference, before['frame_sha256'][str(n)]), gray(path), FLOOR_CROPS)
        if palette and measured['alignment_qualified']:
            colors_before, colors_after = chroma(reference), chroma(path)
            measured['mean_rgb_chroma'] = {name: {'baseline': round(value, 6), 'palette': round(colors_after[name], 6),
                                                 'delta': round(colors_after[name] - value, 6)}
                                           for name, value in colors_before.items()}
        metrics[str(n)] = measured
    if baseline == LAUNCHER_LANDING_RUN:
        return {'landing_launcher_baseline_receipt_sha256': digest, 'metrics': metrics}
    if baseline == LAUNCHER_LIGHT_RUN:
        return {'floor_launcher_baseline_receipt_sha256': digest, 'metrics': metrics,
                'landing_darkened_in_both_matched_frames': all(row['alignment_qualified']
                    and row['crops']['white_landing_wide']['mean']['delta'] <= -6 for row in metrics.values())}
    return {'hdr_launcher_baseline_receipt_sha256': HDR_LAUNCHER_SHA, 'typed_floor_source_sha256': SOURCE_SHA,
            'metrics': metrics, 'sizable_floor_reduction_in_both_matched_frames': all(map(sizable_floor_reduction, metrics.values()))}


if __name__ == '__main__':
    sample = {'alignment_qualified': True, 'crops': {'floor': {'mean': {'delta': -19}, 'p95': {'delta': -18}}}}
    assert sizable_floor_reduction(sample) and not sizable_floor_reduction({'alignment_qualified': False})
    sample['crops']['floor']['p95']['delta'] = -1
    assert not sizable_floor_reduction(sample)
