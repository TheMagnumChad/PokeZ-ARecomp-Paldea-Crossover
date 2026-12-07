"""Check delivery of the one exact generation-range owner in the Violet road trace."""

from argparse import ArgumentParser
from bisect import bisect_left
from hashlib import sha256
import json
import os

from violet_mesagoza_arrival_owners import ARRIVAL, CHECKPOINT, CONFIRM_TICK, PREFIX, read_replay
from violet_poco_path_owner_delta import extent, frame_stamp
from violet_retained_field_owners import SPAWN
from violet_scene_enrollment_attribution import (
    IMAGE, PACK_ARCHIVE, PRIVATE, PROBE, STOCK_BUILD_ID, bounded, capture_name, json_input, require, select_cuts,
)
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


OWNER = 'arc/worlddatasystemobject_generation_rangeobject_generation_range_array.bin.trpak'
MEMBER = SPAWN[OWNER]
CATALOGUE = PRIVATE / 'runs/paldea-unified-encounter-catalogue-01/child.log'
CATALOGUE_SHA = '97e8b050a0f62486c77953811b73c755bc59f9888b6d0709562d35ee0b3e31c2'
RUN = 'bedroom-route-supplied-mesagoza-road-01'
RUN_SHA = 'eb6c09a375c362b8b284966a478ebd3f7f8c359fb38379ad28335d6876f5d3cd'
TRACE_SHA = '85f4ad533d7e1c4efd4969867d6de4d389ea376f450ebea0cca4dfcc6d6d0e7d'
ARRIVAL_SHA = '4f923d3356dbdb86ac33ba8f13a4547fea4ab3afeabc04e18f2d3147c09fe507'
ARRIVAL_FRAMES = {7780: '89d86ff52cfa9a68c52c431d17586018ea493db752b7598f5dc610fb7daf4585',
                  10180: '376bcb6737e11546f24165502f2ea2287de4043a04db26a97b5f2420f5a41b10'}
FRAMES = {7680: 'f3a9841be688e55af55c9743bcd3bdfc37bf2c73b3d3d3e102ba2c0a6469890b',
          10180: '3be5f47afa694a925b1fe24656fcba60c7d87af36fbf950582ef7fae11fbb8e2',
          11180: '4e3e0dd3c402dc1447cdb0cabee3e4c63c33b776a7013e04266d4126da3b97da',
          11680: '8b6f33a8a3e338abd85c7daff63c873944905f02a54abdcd039236192feeea6e'}
CUT_FRAMES = (7680, 11180, 11680)
ARRIVAL_INPUT = [*PREFIX, f'{CONFIRM_TICK} A 10']
SCRIPT = [*ARRIVAL_INPUT, '10450 L 10', '10860 PLUS 10', '11230 LSTICK 0 27300 440', '12020 PLUS 10']
WINDOWS = ('through_first_reviewed_landed_capture', 'landed_capture_to_precontact',
           'precontact_to_first_battle', 'after_first_battle')


def require_catalogue():
    raw, _ = bounded(CATALOGUE, 3286)
    require(len(raw) == 3286 and sha256(raw).hexdigest() == CATALOGUE_SHA, 'generation_exact_catalogue_changed')
    violet = json.loads(raw)['violet']
    exact = [row for row in violet['exact_canonical_owner_samples'] if row['logical_path'] == MEMBER]
    require(exact == [{'logical_path': MEMBER, 'catalogue_owner': OWNER}] and violet['pack_payloads_read'] == 0,
            'generation_exact_member_and_owner_changed')


def reviewed_road():
    probe = json_input(PROBE / 'receipt.json')
    require((probe['kind'], probe['stock_build'], probe['trace_subject'], probe['stock_inputs_unchanged'])
            == ('violet_reference_pack_trace_relink', STOCK_BUILD_ID, PACK_ARCHIVE, True), 'generation_stock_probe_changed')
    root, road, rows, stat = read_replay(RUN, RUN_SHA, SCRIPT, probe)
    require((road['archive_trace']['trace_sha256'], len(rows)) == (TRACE_SHA, 3093), 'generation_road_trace_changed')
    land_root = PROBE / 'qa' / ARRIVAL
    raw, _ = bounded(land_root / 'receipt.json', 64 * 1024)
    require(sha256(raw).hexdigest() == ARRIVAL_SHA, 'generation_original_landing_receipt_changed')
    land = json.loads(raw)
    baseline = road['baseline']
    require((baseline['run'], baseline['receipt_sha256'], baseline['frame'], baseline['frame_sha256'], baseline['checkpoint'])
            == (ARRIVAL, ARRIVAL_SHA, 10180, ARRIVAL_FRAMES[10180], CHECKPOINT)
            and land['scheduled_inputs'] == ARRIVAL_INPUT
            and all(land[key] == road[key] for key in ('launcher_build', 'checkpoint', 'supplied_main_sha256',
                                                       'supplied_seed_receipt_sha256'))
            and land['bound_sha256']['source_romfs_index'] == road['bound_sha256']['source_romfs_index'],
            'generation_landing_checkpoint_or_control_changed')
    approach = [item for item in road['observed_inputs'] if item['input'] == 'LSTICK 0 27300']
    require(len(approach) == 1 and 11230 <= approach[0]['tick'] < 11670
            and 11180 < approach[0]['present'] < 11680, 'generation_precontact_scope_changed')
    for frame, digest in ARRIVAL_FRAMES.items():
        frame_stamp(land_root, land, (capture_name(frame), digest))
    stamps = {frame: frame_stamp(root, road, (capture_name(frame), digest)) for frame, digest in FRAMES.items()}
    require(stamps[7680] < stamps[10180] < stamps[11180], 'generation_expected_increasing_landed_frame_mtimes')
    birth = getattr(stat, 'st_birthtime_ns', stat.st_ctime_ns if os.name == 'nt' else None)
    cuts = select_cuts(list(CUT_FRAMES), stamps, birth, None, CUT_FRAMES[0])
    return road, rows, cuts


def delivery(rows, start, width, cuts):
    stop = start + width
    whole = [{'count': 0, 'first_ordinal_and_observer_ms': None} for _ in WINDOWS]
    precontact = []
    for ordinal, (_, at, size, millis) in enumerate(rows, 1):
        if not start <= at < at + size <= stop:
            continue
        window = bisect_left(cuts, millis)
        if window <= 1:
            precontact.append((at, at + size, millis, ordinal))
        if (at, size) == (start, width):
            row = whole[window]
            row['count'] += 1
            if row['first_ordinal_and_observer_ms'] is None:
                row['first_ordinal_and_observer_ms'] = [ordinal, millis]
    covered = extent(precontact, start, stop)['indexed_prefix_read_bytes'] if precontact else 0
    if any(row['count'] for row in whole[:2]):
        status = 'whole_exact_request_by_precontact'
    elif covered == width:
        status = 'split_contained_coverage_by_precontact'
    elif precontact:
        status = 'partial_contained_coverage_by_precontact'
    else:
        status = 'no_contained_read_by_precontact'
    return {'precontact_delivery': status, 'contained_precontact_prefix_bytes': covered,
            'complete_exact_requests_by_window': dict(zip(WINDOWS, whole, strict=True))}


def probe():
    require_catalogue()
    road, rows, cuts = reviewed_road()
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(sha256(index).hexdigest() == road['bound_sha256']['source_romfs_index'], 'generation_source_index_changed')
    before = source_stamp(IMAGE)
    starts, names, archive_size, _ = load_archive_index(IMAGE)
    require(names.count(OWNER) == 1 and all(at + size <= archive_size for _, at, size, _ in rows),
            'generation_expected_one_indexed_owner_and_bounded_trace')
    i = names.index(OWNER)
    start, stop = starts[i:i + 2]
    result = delivery(rows, start, stop - start, cuts)
    require(source_stamp(IMAGE) == before, 'generation_source_changed')
    return {'owner': OWNER, 'exact_catalogue_member': MEMBER, 'archive_offset': start, 'indexed_width': stop - start,
            'road_trace_sha256': TRACE_SHA, 'coarse_png_write_cut_ms': dict(zip(CUT_FRAMES, cuts, strict=True)),
            'time_basis': 'trace file creation to same-replay PNG write, coarse', 'pack_payloads_read': 0,
            'area_or_spawn_binding_verified': False, **result}


def self_test():
    subject = PACK_ARCHIVE.encode('ascii')
    cuts = [20, 40, 60]
    whole = delivery([(subject, 100, 40, 25), (subject, 100, 40, 44)], 100, 40, cuts)
    assert whole['precontact_delivery'] == 'whole_exact_request_by_precontact'
    assert whole['complete_exact_requests_by_window']['landed_capture_to_precontact'] == {
        'count': 1, 'first_ordinal_and_observer_ms': [1, 25]}
    early = delivery([(subject, 100, 40, 11)], 100, 40, cuts)
    assert early['complete_exact_requests_by_window']['through_first_reviewed_landed_capture']['count'] == 1
    split = delivery([(subject, 100, 15, 25), (subject, 115, 25, 35)], 100, 40, cuts)
    assert split['precontact_delivery'] == 'split_contained_coverage_by_precontact'
    late = delivery([(subject, 90, 60, 25), (subject, 100, 40, 44)], 100, 40, cuts)
    assert late['precontact_delivery'] == 'no_contained_read_by_precontact'
    assert late['complete_exact_requests_by_window']['precontact_to_first_battle']['count'] == 1
    print('Synthetic complete, split and late owner-read classification passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
