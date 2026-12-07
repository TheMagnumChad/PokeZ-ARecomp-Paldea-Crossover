"""Join one exact Violet name pack interval to the sealed matched summary traces."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
import sys

WORK = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK))

from violet_compass_stock_monsname import OWNER, SOURCE_SHA, closed, fnv, pinned, require
from violet_summary_range_join import ARCHIVE, CASES, FRAME_CUTS, PROBE, trace_rows


OWNER_WIDTH = 25_040
CONTENT_JOB = 'paldea-violet-compass-stock-monsname-01'
CONTENT_SHA = '0d5c402075a609b2d9d95c5ca60d3bba4b2703110264929bcaaa6d73dc36e95b'
CONTENT_PROFILE_SHA = '591f3b7d9b026a75ea38e9a0886c319fcb25481d744d916e4d3fae4b9077dd80'
SUMMARY_JOB = 'paldea-violet-summary-range-join-01'
SUMMARY_SHA = 'e7a86c4943f9f101260cc6cf93f8815dcbf159f1a235aebeb11a495aa0bb83e0'
SUMMARY_PROFILE_SHA = '0965ca85707aadd30ae356d15d42949dae1fb0c5d2295b10439547aa087f0d2d'
SUMMARY_SOURCE_SHA = '18575f449c9a856792be49f120d5418f540c4048ad84f5ead1dffb82294e9e39'


def sealed_traces():
    pinned(WORK / 'violet_summary_range_join.py', 16 << 10, SUMMARY_SOURCE_SHA)
    report = closed(SUMMARY_JOB, SUMMARY_SHA, profile_digest=SUMMARY_PROFILE_SHA)
    require(report['reviewed_summary_frame'] == FRAME_CUTS[-1] and report['pack_payloads_read'] == 0
            and set(report['range_attributions_by_selection']) == set(CASES)
            and report['frame_storage_alignment_verified'] is report['selection_caused_archive_read_verified'] is False,
            'The matched summary report or its timing limits changed')
    traces = {}
    matched = []
    for route, (_, receipt_sha, trace_sha, _, count, _) in CASES.items():
        run = PROBE / 'qa' / f'bedroom-route-retained-{route}-summary-01'
        receipt = json.loads(pinned(run / 'receipt.json', 64 << 10, receipt_sha))
        facts = receipt['archive_trace']
        require(receipt['bound_sha256']['source_romfs_index'] == SOURCE_SHA
                and (facts['trace_sha256'], facts['successful_reads']) == (trace_sha, count),
                'A sealed summary source index or trace changed')
        matched.append((receipt['retained_seed_sha256'], facts['probe_sha256']))
        rows = list(trace_rows(BytesIO(pinned(run / 'romfs-reads.log', 64 << 10, trace_sha))))
        require(len(rows) == count, 'The exact summary trace read count changed')
        traces[route] = rows
    require(len(matched) == 2 and matched[0] == matched[1],
            'Expected both original trace captures from the same seed and observer')
    return traces


def measure_coverage(rows, owner_start, owner_width, archive_size):
    owner_end = owner_start + owner_width
    overlaps, complete = [], []
    bounds = []
    for ordinal, (path, at, width, millis) in enumerate(rows, 1):
        end = at + width
        require(path == ARCHIVE and 0 <= at < end <= archive_size, 'An exact summary trace read exceeds the archive')
        left, right = max(owner_start, at), min(owner_end, end)
        if left >= right:
            continue
        overlaps.append((left, right))
        bounds.append(millis)
        if left == owner_start and right == owner_end:
            complete.append({'trace_ordinal': ordinal, 'trace_storage_ms': millis, 'requested_bytes': width,
                             'exact_owner_bounds': at == owner_start and end == owner_end})
    covered, rightmost = 0, owner_start
    for left, right in sorted(overlaps):
        covered += max(0, right - max(left, rightmost))
        rightmost = max(rightmost, right)
    return {'overlap_request_count': len(overlaps), 'partial_request_count': len(overlaps) - len(complete),
            'single_request_full_coverage': bool(complete), 'complete_requests': complete,
            'covered_owner_bytes_union': covered, 'covers_entire_owner_by_union': covered == owner_width,
            'first_overlap_trace_storage_ms': min(bounds) if bounds else None,
            'last_overlap_trace_storage_ms': max(bounds) if bounds else None}


def summary_coverage():
    from probe_world_resources import MiB, _Budget
    from violet_scene_dependencies import Archive
    from violet_scene_enrollment_attribution import IMAGE
    from violet_scene_stage import source_stamp

    deadline = STARTED + .85
    content = closed(CONTENT_JOB, CONTENT_SHA, profile_digest=CONTENT_PROFILE_SHA)
    require(content['kind'] == 'violet_compass_stock_english_monsname' and content['violet_version'] == '4.0.0'
            and content['source_romfs_index_sha256'] == SOURCE_SHA and content['owner'] == OWNER
            and content['encoded_owner_bytes'] == OWNER_WIDTH and content['pack_payloads_read'] == 1,
            'The verified Violet name owner or original index changed')
    traces = sealed_traces()
    pinned(IMAGE.parent / 'index.json', 64 * MiB, SOURCE_SHA)
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = deadline
    budget.check()
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        archive_size = archive.end - archive.start
        owner_start, width = archive.packs.get(fnv(OWNER), (0, 0))
        require(width == OWNER_WIDTH and 16 <= owner_start < owner_start + width <= archive_size
                and archive.total_read == 0 and not archive.opened,
                'The exact footer interval is missing or differs from the verified owner')
    findings = {route: {'trace_sha256': CASES[route][2], 'trace_successful_reads': len(rows),
                        **measure_coverage(rows, owner_start, width, archive_size)}
                for route, rows in traces.items()}
    require(source_stamp(IMAGE) == before and monotonic() < deadline,
            'The Violet source stamp or one-second audit deadline changed')
    return {'kind': 'violet_compass_stock_english_monsname_summary_coverage', 'source_romfs_index_sha256': SOURCE_SHA,
            'content_child_sha256': CONTENT_SHA, 'content_profile_sha256': CONTENT_PROFILE_SHA,
            'matched_summary_child_sha256': SUMMARY_SHA, 'matched_summary_profile_sha256': SUMMARY_PROFILE_SHA,
            'owner': OWNER, 'archive_relative_extent': [owner_start, width], 'pack_payloads_opened': 0,
            'coverage_by_route': findings, 'frame_storage_alignment_verified': False,
            'selection_caused_archive_read_verified': False, 'devid_row_usage_verified': False}


def self_test():
    whole = measure_coverage([(ARCHIVE, 100, 10, 13), (ARCHIVE, 99, 12, 8)], 100, 10, 200)
    assert whole['single_request_full_coverage'] and whole['covered_owner_bytes_union'] == 10
    assert [row['exact_owner_bounds'] for row in whole['complete_requests']] == [True, False]
    assert whole['first_overlap_trace_storage_ms'] == 8

    split = measure_coverage([(ARCHIVE, 100, 5, 1), (ARCHIVE, 105, 5, 2)], 100, 10, 200)
    assert split['covers_entire_owner_by_union'] and not split['single_request_full_coverage']
    assert split['partial_request_count'] == 2 and split['complete_requests'] == []

    partial = measure_coverage([(ARCHIVE, 102, 3, 1), (ARCHIVE, 104, 2, 2), (ARCHIVE, 110, 3, 3)], 100, 10, 200)
    assert not partial['covers_entire_owner_by_union'] and partial['covered_owner_bytes_union'] == 4
    assert partial['partial_request_count'] == 2 and partial['last_overlap_trace_storage_ms'] == 2
    print('Exact and wider full requests, split coverage, and partial union passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--summary-coverage', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(summary_coverage(), allow_nan=False), flush=True)
