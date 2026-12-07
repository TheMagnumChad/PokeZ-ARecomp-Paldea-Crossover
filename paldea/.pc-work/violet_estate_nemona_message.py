"""Verify either sealed Violet estate English message pair against the observed greeting."""

from argparse import ArgumentParser
from hashlib import sha256
import json
import re
import struct
from time import monotonic

from violet_estate_cinematic_owner import INDEX_SHA, LATE, LATE_FRAMES, LATE_PIN, TARGET, baseline
from violet_estate_reminder_message import LEAF_CAP, cached_parsers, labels, matching_id
from violet_estate_stair_entry_owners import (CHECKPOINT, ENTRY, PINS, PRIOR_SHA, IMAGE, PRIVATE, PROBE,
                                             bounded, checked_replay, frame_stamp, json_input, require, source_stamp)
from violet_retained_field_owners import fingerprints
from violet_scene_bedroom_render_closure import verify_source_index
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_room_family import read_member
from za_native_station_asset_identity import member_coverage


CANDIDATE_JOB = 'paldea-violet-estate-stair-entry-candidates-01'
CANDIDATE_SHA = 'c9a770b6da2d473d8677bcd4106ef54c7b1e4ff95bb066d67bb11750ff18b490'
TABLE = 'message/dat/English/script/common_0065.tbl'
TABLE_OWNER = 'arc/messagedatEnglishscriptcommon_0065.tbl.trpak'
TABLE_SPAN = (7196516896, 752)
ENTRY_ROW = (1318, *TABLE_SPAN, 216432)
CINEMATIC_JOB = 'paldea-violet-estate-cinematic-owner-01'
CINEMATIC_SHA = '1fe4afecc6f23fe22cfe4408cf8c9156383430e5afa5774e1cb36b90bf61c6a1'
CINEMATIC_TABLE = 'message/dat/English/script/common_0070.tbl'
CINEMATIC_OWNER = 'arc/messagedatEnglishscriptcommon_0070.tbl.trpak'
CINEMATIC_SPAN = TARGET[1:3]
CINEMATIC_GREETING_ROW = (1558, *CINEMATIC_SPAN, 286643)
GREETING = 'bedroom-route-estate-starter-ready-01'
GREETING_PIN = ('897d86934f5f2bc301e038da52f5433c3b5df9b7d46621b2020fd003049f9096',
                'e0d5225cba2eb96a5135b6dc5d546e7fa1a3b8e4d284cb4c8a9c90887a93f99e', 1566, CHECKPOINT)
GREETING_ROW = (1317, *TABLE_SPAN, 215537)
GREETING_FRAMES = (('f17780.png', '5f918274d088a41de6ecd9e629aaad353aa6a572015fbf9fcfc321076f97e8af'),
                   ('f18680.png', '840749ad8ebd71c4abe6a67c48805fccf06d6448cd590f8085bf307616105850'))
GREETING_PREFIX_LENGTH = 23
GREETING_PREFIX_SHA = '2e58b48f46a7c9e7a797525c4accfe1b519927106b7cb16eaa171590c020ff5d'
PACK_CAP = 64 * 1024


def checked_reads():
    job = PRIVATE / 'runs' / CANDIDATE_JOB
    raw, _ = bounded(job / 'child.log', 16 * 1024)
    slot, prior = json_input(job / 'profile.json'), json.loads(raw)
    ordinal, start, size, millis = ENTRY_ROW
    require((slot['label'], slot['status'], slot['exit_code']) == (CANDIDATE_JOB, 'passed', 0)
            and slot['lease_released'] is True and slot['all_children_exited'] is True
            and sha256(raw).hexdigest() == CANDIDATE_SHA and prior['prior_report_sha256'] == PRIOR_SHA
            and prior['pack_payloads_opened'] == 0 and prior['entry_only_nonoverlapping_requests'] == 25
            and prior['whole_named_story_data_candidates']['tbl'] == {
                'ordinal': ordinal, 'observer_millis': millis, 'read_start': start, 'read_width': size,
                'contained_owner': TABLE_OWNER, 'exact_whole_named_owner_read': True},
            'nemona_message_exact_stair_entry_candidate_changed')
    retained = fingerprints()
    entry, entry_rows, _ = checked_replay(ENTRY, PINS[ENTRY], retained)
    greeting, rows, trace_stat = checked_replay(GREETING, GREETING_PIN, retained)
    require(all(entry[key] == greeting[key] for key in ('scheduled_inputs', 'observed_inputs', 'bound_sha256'))
            and entry_rows[ENTRY_ROW[0] - 1] == ENTRY_ROW and rows[GREETING_ROW[0] - 1] == GREETING_ROW,
            'nemona_message_exact_repeated_table_owner_read_changed')
    return reviewed_reads(greeting, rows, trace_stat, GREETING_ROW)


def checked_cinematic_reads():
    job = PRIVATE / 'runs' / CINEMATIC_JOB
    raw, _ = bounded(job / 'child.log', 16 * 1024)
    slot, prior = json_input(job / 'profile.json'), json.loads(raw)
    require((slot['label'], slot['status'], slot['exit_code']) == (CINEMATIC_JOB, 'passed', 0)
            and slot['lease_released'] is True and slot['all_children_exited'] is True
            and sha256(raw).hexdigest() == CINEMATIC_SHA
            and (prior['kind'], tuple(prior['fixed_read']), prior['source_index_sha256'])
            == ('violet_estate_cinematic_one_read_owner', TARGET, INDEX_SHA)
            and (prior['coverage'], prior['owner'], prior['role_from_owner_name'], prior['pack_payloads_opened'])
            == ('whole_named_story_owner', CINEMATIC_OWNER, 'message', 0),
            'nemona_message_exact_cinematic_candidate_changed')
    retained = fingerprints()
    late, late_rows, _ = checked_replay(LATE, LATE_PIN, retained)
    greeting, rows, stamp = checked_replay(GREETING, GREETING_PIN, retained)
    require(greeting['baseline'] == baseline(LATE, LATE_PIN, LATE_FRAMES[-1])
            and all(late[key] == greeting[key] for key in ('scheduled_inputs', 'observed_inputs', 'bound_sha256'))
            and greeting['bound_sha256']['source_romfs_index'] == INDEX_SHA
            and late_rows[TARGET[0] - 1] == TARGET and rows[CINEMATIC_GREETING_ROW[0] - 1] == CINEMATIC_GREETING_ROW,
            'nemona_message_exact_cinematic_replay_or_table_read_changed')
    return reviewed_reads(greeting, rows, stamp, CINEMATIC_GREETING_ROW)


def reviewed_reads(greeting, rows, trace_stat, owner_read):
    birth = getattr(trace_stat, 'st_birthtime_ns', trace_stat.st_ctime_ns)
    cuts = [(frame_stamp(PROBE / 'qa' / GREETING, greeting, frame) - birth) // 1_000_000
            for frame in GREETING_FRAMES]
    require(0 < owner_read[3] < cuts[0] < cuts[1] < 360_000, 'nemona_message_reviewed_frame_order_changed')
    return [(n, start, start + size, millis) for n, start, size, millis in rows if millis <= cuts[0]], cuts


def decode_observed(archive, owner, path, span, reads):
    archive.read_pack(owner, maximum_width=span[1])
    coverage = member_coverage(archive, owner, path, reads)
    if not coverage:
        return None, None
    row, body, refusal = read_member(archive, owner, fnv(path), LEAF_CAP)
    require(refusal is None and row['member_hash'] == f'{fnv(path):016x}'
            and 0 < len(body) == row['decoded_size_declared'] <= LEAF_CAP
            and row['encoded_bytes'] == coverage['encoded_size'] <= span[1],
            'nemona_message_exact_bounded_member_decode_changed')
    return body, dict(row, native_encoded_member_coverage=coverage)


def check_pair(table_path, table_owner, table_span, candidate_sha, reads, cuts, *,
               trace_sha=GREETING_PIN[1], display_sha=GREETING_PREFIX_SHA,
               prefix_length=GREETING_PREFIX_LENGTH, fragment_length=None):
    dat_path = table_path.removesuffix('.tbl') + '.dat'
    verify_source_index()
    stamp = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 14
    tbl_key, dat_key = fnv(table_path), fnv(dat_path)
    require(tbl_key != dat_key and 'arc/' + table_path.replace('/', '') + '.trpak' == table_owner,
            'nemona_message_exact_path_grammar_or_keys_changed')
    owners = archive_members(IMAGE, stamp[0], {tbl_key, dat_key}, budget)
    require(owners[tbl_key] == [table_owner], 'nemona_message_exact_table_owner_missing_or_ambiguous')
    report = {'candidate_receipt_sha256': candidate_sha, 'greeting_trace_sha256': trace_sha,
              'reviewed_frame_cuts_ms': cuts, 'table_path': table_path, 'dat_path_candidate': dat_path,
              'dat_directory_owners': owners[dat_key], 'pack_payloads_opened': 0, 'member_payloads_decoded': 0,
              'table_label_to_dat_entry_mapping_verified': False, 'live_dialogue_dispatch_verified': False,
              'dialogue_or_payload_emitted': False}
    known = cached_parsers()
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(table_owner)) == table_span, 'nemona_message_exact_table_pack_span_changed')
        table, table_row = decode_observed(archive, table_owner, table_path, table_span, reads)
        require(table_row is not None, 'nemona_message_exact_table_member_coverage_missing')
        label_list, _ = labels(table, known)
        report.update(table=table_row, verified_ahtb_labels=len(label_list), member_payloads_decoded=1,
                      status='dat_has_no_unique_directory_owner')
        if len(owners[dat_key]) == 1:
            owner, = owners[dat_key]
            span = archive.packs.get(fnv(owner))
            report.update(dat_owner_range=span, status='dat_owner_has_no_bounded_full_read_before_greeting')
            if span and 0 < span[1] <= PACK_CAP and any(
                    (start, stop - start) == span for _, start, stop, _ in reads):
                dat, dat_row = decode_observed(archive, owner, dat_path, span, reads)
                report['status'] = 'dat_exact_encoded_member_coverage_missing'
                if dat_row is not None:
                    match = matching_id(dat, label_list, known, display_sha=display_sha,
                                        prefix_length=prefix_length, fragment_length=fragment_length)
                    match.pop('exact_message')
                    scope = 'prefix' if fragment_length is None else 'fragment'
                    report.update(dat=dat_row, member_payloads_decoded=2, **match,
                                  status=f'unique_reviewed_display_{scope}_match' if match['matching_record_count'] == 1
                                  else f'reviewed_display_{scope}_not_unique')
                    if fragment_length is not None:
                        ordinal = match['exact_dat_ordinal']
                        report['fragment_match_aligned_label'] = label_list[ordinal] if (
                            ordinal is not None and match['label_and_text_counts_agree']) else None
                        if len(label_list) == match['validated_dat_records'] + 1:
                            report['extra_terminal_label'] = label_list[-1]
        report['pack_payloads_opened'] = len(archive.opened)
        require(report['pack_payloads_opened'] <= 2 and archive.total_read <= table_span[1] + PACK_CAP,
                'nemona_message_two_member_read_bound_changed')
    require(source_stamp(IMAGE) == stamp, 'nemona_message_source_changed')
    return report


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--cinematic', action='store_true')
    if parser.parse_args().cinematic:
        report = check_pair(CINEMATIC_TABLE, CINEMATIC_OWNER, CINEMATIC_SPAN, CINEMATIC_SHA, *checked_cinematic_reads())
    else:
        report = check_pair(TABLE, TABLE_OWNER, TABLE_SPAN, CANDIDATE_SHA, *checked_reads())
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'violet_estate_nemona_message_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
