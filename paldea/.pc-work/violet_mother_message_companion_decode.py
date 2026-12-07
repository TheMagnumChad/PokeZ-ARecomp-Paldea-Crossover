"""Check the verified kitchen .dat member with the two bounded dialogue predicates."""

from hashlib import sha256
import json
import re
from time import monotonic

from violet_mother_message_companion import COMPANION, TABLE_OWNER, TABLE_REPORT_SHA, TRACE_SHA, WINDOW, accepted_table, inspect_owner
from violet_mother_message_table import DATA, IMAGE, accepted_trace, bounded, dialogue_predicates, source_stamp
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_room_family import read_member


COMPANION_RECEIPT_SHA = 'a2f1295c90fcf4760082e383374f4ae891b8d335b060ac70926ff33b37331722'
EXACT_HASH = '6d1fec59f4b70864'
EXACT_OWNER_RANGE = (5513576560, 1328)
EXACT_PAYLOAD_RANGE = (5513576836, 1024)
DECODED_BYTES = 1216
NATIVE_ORDINAL = 343


def accepted_companion():
    raw, _ = bounded(DATA / 'violet-mother-message-companion-01.json', 32 * 1024)
    if sha256(raw).hexdigest() != COMPANION_RECEIPT_SHA:
        raise ValueError('mother_message_dat_verified_companion_receipt_digest_changed')
    report = json.loads(raw)
    expected_key = f'{fnv(COMPANION):016x}'
    member = report['member']
    coverage = report['complete_table_window_member_coverage']
    if (report['kind'] != 'violet_mother_message_companion_probe' or report['source_unchanged'] is not True
            or report['logical_path_hypothesis'] != COMPANION or report['member_hash'] != expected_key or expected_key != EXACT_HASH
            or report['catalogue_owners'] != [TABLE_OWNER] or tuple(report['indexed_owner_range']) != EXACT_OWNER_RANGE
            or report['status'] != 'whole_encoded_companion_observed' or report['same_owner_as_table'] is not True
            or report['accepted_table_receipt_sha256'] != TABLE_REPORT_SHA or report['native_kitchen_trace_sha256'] != TRACE_SHA
            or tuple(report['coarse_table_window_ms']) != WINDOW or report['member_payloads_decoded'] != 0
            or report['member_payloads_written'] != 0 or report['shared_complete_coverage_read_ordinals'] != [NATIVE_ORDINAL]
            or member != {'pack': TABLE_OWNER, 'member_hash': expected_key, 'encoded_bytes': EXACT_PAYLOAD_RANGE[1],
                          'decoded_size_declared': DECODED_BYTES, 'encoding': 'oodle'}
            or coverage != report['complete_native_kitchen_member_coverage']
            or (coverage['archive_offset'], coverage['encoded_size']) != EXACT_PAYLOAD_RANGE
            or coverage['baseline_reads'] != [{'ordinal': NATIVE_ORDINAL, 'millis': 86176,
                                              'member_bytes_in_read': EXACT_PAYLOAD_RANGE[1]}]):
        raise ValueError('mother_message_dat_exact_companion_identity_changed')
    return report


def main():
    companion = accepted_companion()
    table = accepted_table()
    trace = accepted_trace()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 14
    key = fnv(COMPANION)
    if archive_members(IMAGE, before[0], {key}, budget)[key] != [TABLE_OWNER]:
        raise ValueError('mother_message_dat_catalogue_owner_changed')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if archive.packs.get(fnv(TABLE_OWNER)) != EXACT_OWNER_RANGE:
            raise ValueError('mother_message_dat_verified_owner_interval_changed')
        observed = inspect_owner(archive, trace, TABLE_OWNER, key, table)
        expected = {field: companion[field] for field in observed}
        expected['indexed_owner_range'] = EXACT_OWNER_RANGE
        if observed != expected or observed['status'] != companion['status']:
            raise ValueError('mother_message_dat_full_native_range_changed')
        member, payload, reason = read_member(archive, TABLE_OWNER, key, DECODED_BYTES)
        if (reason or len(payload) != DECODED_BYTES or archive.total_read != EXACT_OWNER_RANGE[1]
                or {field: member[field] for field in companion['member']} != companion['member']):
            raise ValueError('mother_message_dat_exact_member_decode_refused')
        predicates = dialogue_predicates(payload, budget)
    if source_stamp(IMAGE) != before:
        raise ValueError('mother_message_dat_source_changed')
    result = {'kind': 'violet_mother_message_companion_decode', 'logical_path': COMPANION,
              'accepted_companion_receipt_sha256': COMPANION_RECEIPT_SHA, 'accepted_table_receipt_sha256': TABLE_REPORT_SHA,
              'native_kitchen_trace_sha256': TRACE_SHA, 'member': member,
              'complete_table_window_member_coverage': observed['complete_table_window_member_coverage'],
              'observed_table_relationship': {'shared_archive_owner': TABLE_OWNER, 'shared_native_read_ordinal': NATIVE_ORDINAL},
              'display_predicates': predicates,
              'decoded_members': 1, 'member_payloads_written': 0, 'source_unchanged': True,
              'table_label_to_dat_entry_mapping_verified': False, 'native_message_id_or_dispatch_verified': False}
    with (DATA / 'violet-mother-message-companion-decode-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps({'decoded_members': 1, 'predicate_scope': predicates['result_scope'],
                      'first_match': predicates['first']['match'], 'second_match': predicates['second']['match']}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'mother_message_companion_decode_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
