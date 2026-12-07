"""Test the one conventional English message companion against the kitchen trace."""

from hashlib import sha256
from io import BytesIO
import json
import re
from time import monotonic

from violet_mother_message_table import (
    ATTRIBUTION_SHA, DATA, IMAGE, OWNER as TABLE_OWNER, PACK_CAP, PATH as TABLE_PATH, RECEIPT_SHA, TRACE_SHA, WINDOW,
    accepted_trace, bounded, source_stamp,
)
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_enrollment_attribution import PACK_ARCHIVE, trace_rows
from za_native_station_asset_identity import member_coverage


TABLE_REPORT_SHA = '5a12a9076b9d71d91166f1a5739048943098fc5f20f053416d74820e16884fda'
TABLE_DECODED_SHA = '56842eda86501241adcf807431deac2cec1df61cbc6eb2044adb4264a5ce4e03'
COMPANION = TABLE_PATH.removesuffix('.tbl') + '.dat'


def accepted_table():
    raw, _ = bounded(DATA / 'violet-mother-message-table-01.json', 32 * 1024)
    if sha256(raw).hexdigest() != TABLE_REPORT_SHA:
        raise ValueError('mother_message_companion_table_receipt_digest_changed')
    receipt = json.loads(raw)
    member, witness = receipt['member'], receipt['complete_native_encoded_member_coverage']
    if (receipt['kind'] != 'violet_mother_message_table_probe' or receipt['logical_path'] != TABLE_PATH
            or receipt['decoded_members'] != 1 or receipt['source_unchanged'] is not True
            or receipt['native_kitchen_receipt_sha256'] != RECEIPT_SHA or receipt['native_kitchen_trace_sha256'] != TRACE_SHA
            or receipt['native_kitchen_attribution_sha256'] != ATTRIBUTION_SHA or tuple(receipt['coarse_trace_window_ms']) != WINDOW
            or (member['pack'], member['member_hash'], member['decoded_size_declared'], member['decoded_sha256'])
            != (TABLE_OWNER, f'{fnv(TABLE_PATH):016x}', 310, TABLE_DECODED_SHA)
            or witness['encoded_size'] != member['encoded_bytes'] or not witness['baseline_reads']):
        raise ValueError('mother_message_companion_verified_table_identity_changed')
    return receipt


def candidate_reads(archive_size, interval, raw):
    start, width = interval
    retained = []
    cross_boundary = count = 0
    for count, (subject, at, size, millis) in enumerate(trace_rows(BytesIO(raw)), 1):
        stop = at + size
        if subject != PACK_ARCHIVE.encode('ascii') or not size or stop > archive_size:
            raise ValueError('mother_message_companion_kitchen_trace_row_outside_archive')
        if start <= at < stop <= start + width:
            retained.append((count, at, stop, millis))
        elif at < start + width and stop > start:
            cross_boundary += 1
    if count != 343:
        raise ValueError('mother_message_companion_kitchen_trace_row_count_changed')
    return retained, cross_boundary


def inspect_owner(archive, raw, owner, key, table):
    interval = archive.packs.get(fnv(owner))
    result = {'indexed_owner_range': interval, 'same_owner_as_table': owner == TABLE_OWNER, 'owner_pack_blocks_opened': 0}
    if interval is None or not 0 < interval[1]:
        return dict(result, status='catalogue_owner_not_indexed')
    if owner == TABLE_OWNER and tuple(table['indexed_owner_range']) != interval:
        raise ValueError('mother_message_companion_shared_table_owner_span_changed')
    reads, crossing = candidate_reads(archive.end - archive.start, interval, raw)
    phase = [row for row in reads if WINDOW[0] < row[3] <= WINDOW[1]]
    result.update(contained_kitchen_owner_reads=len(reads), contained_kitchen_window_owner_reads=len(phase),
                  cross_boundary_owner_overlaps=crossing)
    if not reads:
        return dict(result, status='catalogue_owner_without_contained_kitchen_reads')
    if interval[1] > PACK_CAP:
        return dict(result, status='observed_owner_outside_pack_metadata_bound')
    archive.read_pack(owner, maximum_width=PACK_CAP)
    result['owner_pack_blocks_opened'] = 1
    if owner == TABLE_OWNER and member_coverage(archive, owner, TABLE_PATH, phase) != table['complete_native_encoded_member_coverage']:
        raise ValueError('mother_message_companion_same_pack_table_read_changed')
    member, _ = archive.member(owner, key, decode=False)
    if (not member or member['pack'] != owner or member['member_hash'] != f'{key:016x}'
            or not 0 < member['encoded_bytes'] <= interval[1]):
        return dict(result, status='exact_member_metadata_absent_or_unusable')
    full = member_coverage(archive, owner, COMPANION, reads)
    in_window = member_coverage(archive, owner, COMPANION, phase)
    table_ordinals = {row['ordinal'] for row in table['complete_native_encoded_member_coverage']['baseline_reads']}
    overlap = sorted({row['ordinal'] for row in (full or {}).get('baseline_reads', [])} & table_ordinals)
    return dict(result, status='whole_encoded_companion_observed' if full else 'exact_member_without_complete_kitchen_read',
                member=member, complete_native_kitchen_member_coverage=full, complete_table_window_member_coverage=in_window,
                shared_complete_coverage_read_ordinals=overlap)


def main():
    table = accepted_table()
    raw = accepted_trace()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 14
    key = fnv(COMPANION)
    if key == fnv(TABLE_PATH):
        raise ValueError('mother_message_companion_catalogue_key_collision')
    owners = archive_members(IMAGE, before[0], {key}, budget)[key]
    probe = {'status': 'no_exact_companion_catalogue_owner' if not owners else 'ambiguous_companion_catalogue_owner',
             'owner_pack_blocks_opened': 0}
    if len(owners) == 1:
        with IMAGE.open('rb') as stream:
            probe = inspect_owner(Archive(IMAGE, stream, budget), raw, owners[0], key, table)
    if source_stamp(IMAGE) != before:
        raise ValueError('mother_message_companion_source_changed')
    result = {'kind': 'violet_mother_message_companion_probe', 'logical_path_hypothesis': COMPANION,
              'member_hash': f'{key:016x}', 'catalogue_owners': owners, **probe,
              'accepted_table_receipt_sha256': TABLE_REPORT_SHA, 'native_kitchen_trace_sha256': TRACE_SHA,
              'coarse_table_window_ms': WINDOW, 'source_unchanged': True,
              'member_payloads_decoded': 0, 'member_payloads_written': 0, 'table_to_companion_binding_verified': False}
    with (DATA / 'violet-mother-message-companion-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps({'status': result['status'], 'candidate_owners': len(owners),
                      'complete_kitchen_window_member_coverage': bool(result.get('complete_table_window_member_coverage')),
                      'member_payloads_decoded': 0}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'mother_message_companion_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
