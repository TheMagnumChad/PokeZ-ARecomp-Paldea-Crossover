"""Resolve only the canonical English Y-map point-name companion and match the reviewed title."""

from time import monotonic

START = monotonic()

from argparse import ArgumentParser
from hashlib import sha256
import json
import re
import struct

import violet_poco_ymap_source as source


SOURCE_JOB = 'paldea-violet-poco-ymap-source-01'
CHILD_SHA = 'e9ac22d8034aae69804f15125a4e9cc1659c7cc9ce5546fbe5561962110386ba'
RELEASE_SHA = 'affe3c2eaa11cf23bb74c8ee8d96f93c999ce7b2f59faaa2848803d96f35a821'
TBL_KEY = '535e2f0c06899498'
TBL_SHA = '5eb98919b888678d0082d499744b47ec19a12b53f94d91e1a92f85549f71c57f'
TBL_SIZE = 5_530
LABEL_COUNT = 153
CARRIER_JOB = 'paldea-violet-poco-ymap-point-name-01'
CARRIER_CHILD_SHA = 'ab7ef0b1b82ef9e4045b07bfaa812fc5f13ab48c3a34b84e67f530118ede2378'
CARRIER_RELEASE_SHA = 'c4425151c30fd798d7aa33c2de735d5dfa63952d899d224cd172b3f3dc508bde'
DAT_KEY = 'ca83b90bb983f57b'
DAT_OWNER = 'arc/ymap_e.trpak'
DAT_INTERVAL = (25_054_240, 54_544)
DAT_DECODE_LIMIT = 64 << 10
OWNER_NAME = re.compile(r'arc/[A-Za-z0-9_./-]{1,180}\.trpak\Z')
ALIGNMENT_JOB = 'paldea-violet-poco-ymap-point-name-02'
ALIGNMENT_CHILD_SHA = '226e95129c10236d1dcd6ad3fd04b05f989c72b363b89f8d6adb93201b1fefc2'
ALIGNMENT_RELEASE_SHA = '2fe3e26897a53d206e3279c8fe301c72505a6ca20ad1f343b930073525c51695'
DAT_SHA = 'fa89d68d31512bd8399957f3a57000d02ceadb30fa0d7c9c136f721727776b81'
DAT_SIZE = 6_984
TERMINAL_LABEL = 'msg_ymap_point_name_max'


def prior_packet(private, bounded):
    root = private / 'runs' / SOURCE_JOB
    raw, _ = bounded(root / 'child.log', 64 << 10)
    profile, _ = bounded(root / 'profile.json', 16 << 10)
    source.require((sha256(raw).hexdigest(), sha256(profile).hexdigest()) == (CHILD_SHA, RELEASE_SHA),
                   'released_ymap_packet_digest_changed')
    closed = json.loads(profile)
    proof = json.loads(raw)
    owner = proof['owners'][source.NAMES]
    tbl, = owner['members']
    names = proof['point_name']
    source.require((closed['label'], closed['status'], closed['exit_code']) == (SOURCE_JOB, 'passed', 0)
                   and closed['lease_released'] is True and closed['all_children_exited'] is True
                   and proof['kind'] == 'violet_original_poco_ymap_source_packet'
                   and proof['fly_receipts'] == {key: row[0] for key, row in source.REPLAYS.items()}
                   and proof['pack_blocks_opened'] == 3 and proof['raw_payload_output_bytes'] == 0
                   and (owner['archive_interval_start'], owner['archive_interval_bytes']) == source.PACKS[source.NAMES]
                   and (tbl['member_hash'], tbl['decoded_sha256'], tbl['decoded_size_declared'],
                        tbl['exact_logical_path_hash_match'], tbl['content_type'])
                   == (TBL_KEY, TBL_SHA, TBL_SIZE, source.TABLE, 'AHTB')
                   and (names['table_status'], names['label_count'], names['dat_status'], names['dat_owner_matches'])
                   == ('validated_ahtb', LABEL_COUNT, 'absent', 0), 'released_ymap_packet_scope_changed')


def carrier_matches(report, closed):
    return ((closed['label'], closed['status'], closed['exit_code']) == (CARRIER_JOB, 'passed', 0)
            and closed['lease_released'] is True and closed['all_children_exited'] is True
            and report['kind'] == 'violet_original_poco_ymap_point_name'
            and (report['source_packet_sha256'], report['source_packet_release_sha256']) == (CHILD_SHA, RELEASE_SHA)
            and (report['exact_dat_path'], report['exact_dat_key'], report['dat_directory_matches'])
            == (source.DAT, DAT_KEY, 1)
            and (report['dat_owner'], tuple(report['dat_owner_archive_interval'])) == (DAT_OWNER, DAT_INTERVAL)
            and report['status'] == 'unique_exact_dat_owner_exceeds_byte_bound'
            and report['pack_blocks_opened'] == 0 and report['raw_payload_output_bytes'] == 0)


def prior_carrier(private, bounded):
    root = private / 'runs' / CARRIER_JOB
    raw, _ = bounded(root / 'child.log', 16 << 10)
    profile, _ = bounded(root / 'profile.json', 16 << 10)
    source.require((sha256(raw).hexdigest(), sha256(profile).hexdigest()) == (CARRIER_CHILD_SHA, CARRIER_RELEASE_SHA),
                   'released_point_name_carrier_digest_changed')
    source.require(carrier_matches(json.loads(raw), json.loads(profile)), 'released_point_name_carrier_scope_changed')


def prior_alignment(private, bounded):
    root = private / 'runs' / ALIGNMENT_JOB
    raw, _ = bounded(root / 'child.log', 16 << 10)
    profile, _ = bounded(root / 'profile.json', 16 << 10)
    source.require((sha256(raw).hexdigest(), sha256(profile).hexdigest())
                   == (ALIGNMENT_CHILD_SHA, ALIGNMENT_RELEASE_SHA), 'released_title_pair_digest_changed')
    closed, report = json.loads(profile), json.loads(raw)
    dat, pair = report['dat_member'], report['point_name']
    source.require((closed['label'], closed['status'], closed['exit_code']) == (ALIGNMENT_JOB, 'passed', 0)
                   and closed['lease_released'] is True and closed['all_children_exited'] is True
                   and report['kind'] == 'violet_original_poco_ymap_point_name'
                   and (report['source_packet_sha256'], report['source_packet_release_sha256'])
                   == (CHILD_SHA, RELEASE_SHA)
                   and (report['carrier_witness_sha256'], report['carrier_witness_release_sha256'])
                   == (CARRIER_CHILD_SHA, CARRIER_RELEASE_SHA)
                   and (report['exact_dat_path'], report['exact_dat_key'], report['dat_directory_matches'])
                   == (source.DAT, DAT_KEY, 1)
                   and (report['dat_owner'], tuple(report['dat_owner_archive_interval'])) == (DAT_OWNER, DAT_INTERVAL)
                   and report['status'] == 'exact_title_label_alignment_or_key_unverified'
                   and report['pack_blocks_opened'] == 2 and report['raw_payload_output_bytes'] == 0
                   and (dat['member_hash'], dat['decoded_size_declared'], dat['decoded_sha256'])
                   == (DAT_KEY, DAT_SIZE, DAT_SHA)
                   and (pair['table_status'], pair['dat_status'], pair['label_count'], pair['dat_display_matches'])
                   == ('validated_ahtb', 'validated_dat', LABEL_COUNT, 1), 'released_title_pair_scope_changed')


def resolve_owner(entries):
    if not entries:
        return 'exact_dat_key_absent_from_directory', None
    if len(entries) != 1:
        return 'exact_dat_directory_entries_ambiguous', None
    owner = entries[0]
    if not OWNER_NAME.fullmatch(owner) or any(part in ('', '.', '..') for part in owner.split('/')):
        return 'exact_dat_owner_name_unverified', None
    if owner in source.PACKS:
        return 'exact_dat_owner_conflicts_with_released_packet', None
    if owner != DAT_OWNER:
        return 'exact_dat_owner_not_the_released_carrier', None
    return 'unique_exact_dat_owner', owner


def title_status(pair):
    if pair['dat_status'] != 'validated_dat':
        return pair['dat_status']
    if pair['title_status'] == 'unique_exact_label_and_dat_title':
        return pair['title_status']
    return {0: 'exact_title_not_found_in_dat', 1: 'exact_title_label_alignment_or_key_unverified'}.get(
        pair['dat_display_matches'], 'exact_title_duplicate_in_dat')


def aligned_point_name(names, keys, match):
    rows = match['validated_dat_records']
    ordinal = match['exact_dat_ordinal']
    matches = match['matching_record_count']
    extra_terminal = len(names) == rows + 1 and names[-1] == TERMINAL_LABEL and TERMINAL_LABEL not in names[:-1]
    if len(names) == rows:
        alignment = 'equal_counts'
    elif extra_terminal:
        alignment = 'one_exact_terminal_sentinel'
    else:
        alignment = 'unverified'
    result = {'dat_row_count': rows, 'label_count': len(names), 'exact_dat_ordinal': ordinal,
              'dat_display_matches': matches, 'label_alignment': alignment, 'exact_terminal_sentinel_matches': extra_terminal}
    if matches != 1:
        result['status'] = 'exact_title_not_found_in_dat' if matches == 0 else 'exact_title_duplicate_in_dat'
    elif alignment == 'unverified':
        result['status'] = 'label_count_or_terminal_sentinel_unverified'
    elif ordinal is None or not 0 <= ordinal < rows or len(keys) != len(names) or len(set(keys)) != len(keys):
        result['status'] = 'exact_native_label_key_unverified'
    else:
        result.update(status='exact_title_key_verified', table_label_ordinal=ordinal,
                      native_ahtb_key=f'{keys[ordinal]:016x}',
                      label_sha256=sha256(names[ordinal].encode('ascii')).hexdigest())
    return result


def probe(*, align=False):
    from violet_estate_reminder_message import cached_parsers, labels, matching_id
    from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
    from violet_scene_enrollment_attribution import IMAGE, PRIVATE, PROBE, STOCK_BUILD_ID, bounded
    from violet_scene_room_family import read_member
    from violet_scene_stage import source_stamp

    budget = _Budget()
    budget.deadline = START + source.TIME_LIMIT
    prior_packet(PRIVATE, bounded)
    prior_carrier(PRIVATE, bounded)
    if align:
        prior_alignment(PRIVATE, bounded)
    index_sha = source.admission(PROBE, PRIVATE, bounded, STOCK_BUILD_ID)
    raw_index, _ = bounded(IMAGE.parent / 'index.json', 64 << 20)
    source.require(sha256(raw_index).hexdigest() == index_sha, 'original_romfs_index_changed')
    del raw_index
    before = source_stamp(IMAGE)
    tbl_key, dat_key = fnv(source.TABLE), fnv(source.DAT)
    source.require((f'{tbl_key:016x}', f'{dat_key:016x}') == (TBL_KEY, DAT_KEY),
                   'original_point_name_member_key_changed')
    budget.check()
    entries = archive_members(IMAGE, before[0], {dat_key}, budget)[dat_key]
    status, owner = resolve_owner(entries)
    report = {'kind': 'violet_original_poco_ymap_point_name', 'source_packet_sha256': CHILD_SHA,
              'source_packet_release_sha256': RELEASE_SHA, 'carrier_witness_sha256': CARRIER_CHILD_SHA,
              'carrier_witness_release_sha256': CARRIER_RELEASE_SHA, 'exact_dat_path': source.DAT,
              'exact_dat_key': f'{dat_key:016x}', 'dat_directory_matches': len(entries),
              'status': status, 'pack_blocks_opened': 0, 'raw_payload_output_bytes': 0}
    if owner is not None:
        with IMAGE.open('rb') as stream:
            archive = Archive(IMAGE, stream, budget)
            span = archive.packs.get(fnv(owner))
            report.update(dat_owner=owner, dat_owner_archive_interval=span)
            source.require(archive.packs.get(fnv(source.NAMES)) == source.PACKS[source.NAMES],
                           'exact_point_name_table_owner_interval_changed')
            if span is None:
                report['status'] = 'exact_dat_directory_owner_missing_from_pack_index'
            elif span != DAT_INTERVAL:
                report['status'] = 'exact_dat_carrier_interval_changed'
            else:
                archive.read_pack(owner, maximum_width=span[1])
                dat, dat_payload, refusal = read_member(archive, owner, dat_key, DAT_DECODE_LIMIT)
                if refusal:
                    report.update(status=refusal, dat_member=dat)
                else:
                    table_width = source.PACKS[source.NAMES][1]
                    archive.read_pack(source.NAMES, maximum_width=table_width)
                    table, tbl_payload, refusal = read_member(archive, source.NAMES, tbl_key, TBL_SIZE)
                    source.require(not refusal and table['decoded_sha256'] == TBL_SHA and len(tbl_payload) == TBL_SIZE,
                                   'exact_point_name_table_member_changed')
                    known = cached_parsers()
                    if align:
                        source.require(dat['decoded_sha256'] == DAT_SHA and len(dat_payload) == DAT_SIZE,
                                       'exact_point_name_dat_member_changed')
                        names, keys = labels(tbl_payload, known)
                        match = matching_id(dat_payload, names, known, display_sha=source.TITLE_DIGEST)
                        pair = aligned_point_name(names, keys, match)
                        report.update(kind='violet_original_poco_ymap_point_name_alignment',
                                      title_pair_witness_sha256=ALIGNMENT_CHILD_SHA,
                                      title_pair_witness_release_sha256=ALIGNMENT_RELEASE_SHA,
                                      status=pair['status'], dat_member=dat, point_name=pair)
                    else:
                        pair = source.message_pair({source.TABLE: [(source.NAMES, tbl_payload)],
                                                    source.DAT: [(owner, dat_payload)]}, labels, matching_id, known)
                        report.update(status=title_status(pair), dat_member=dat, point_name=pair)
                    source.require(pair.get('label_count') == LABEL_COUNT, 'exact_point_name_label_count_changed')
                allowed = {owner: span[1], source.NAMES: source.PACKS[source.NAMES][1]}
                source.require(set(archive.opened) <= set(allowed)
                               and archive.total_read == sum(allowed[name] for name in archive.opened),
                               'original_point_name_pack_read_scope_changed')
                report['pack_blocks_opened'] = len(archive.opened)
    budget.check()
    source.require(source_stamp(IMAGE) == before, 'original_romfs_stamp_changed')
    return report


def self_test():
    owner = 'arc/english_common.trpak'
    assert resolve_owner([]) == ('exact_dat_key_absent_from_directory', None)
    assert resolve_owner([owner, owner]) == ('exact_dat_directory_entries_ambiguous', None)
    assert resolve_owner(['arc/../outside.trpak']) == ('exact_dat_owner_name_unverified', None)
    assert resolve_owner([source.NAMES]) == ('exact_dat_owner_conflicts_with_released_packet', None)
    assert resolve_owner([owner]) == ('exact_dat_owner_not_the_released_carrier', None)
    assert resolve_owner([DAT_OWNER]) == ('unique_exact_dat_owner', DAT_OWNER)
    closed = {'label': CARRIER_JOB, 'status': 'passed', 'exit_code': 0, 'lease_released': True,
              'all_children_exited': True}
    witness = {'kind': 'violet_original_poco_ymap_point_name', 'source_packet_sha256': CHILD_SHA,
               'source_packet_release_sha256': RELEASE_SHA, 'exact_dat_path': source.DAT, 'exact_dat_key': DAT_KEY,
               'dat_directory_matches': 1, 'dat_owner': DAT_OWNER, 'dat_owner_archive_interval': list(DAT_INTERVAL),
               'status': 'unique_exact_dat_owner_exceeds_byte_bound', 'pack_blocks_opened': 0,
               'raw_payload_output_bytes': 0}
    assert carrier_matches(witness, closed)
    assert not carrier_matches(witness | {'dat_owner_archive_interval': [DAT_INTERVAL[0], DAT_INTERVAL[1] + 1]}, closed)
    assert not carrier_matches(witness | {'dat_owner': owner}, closed)
    assert not carrier_matches(witness, closed | {'lease_released': False})
    pair = {'dat_status': 'validated_dat', 'title_status': 'unbound', 'dat_display_matches': 2}
    assert title_status(pair) == 'exact_title_duplicate_in_dat'
    assert title_status(pair | {'dat_display_matches': 0}) == 'exact_title_not_found_in_dat'
    assert title_status(pair | {'dat_display_matches': 1}) == 'exact_title_label_alignment_or_key_unverified'
    assert title_status(pair | {'dat_status': 'dat_structure_unverified'}) == 'dat_structure_unverified'
    match = {'validated_dat_records': 2, 'exact_dat_ordinal': 1, 'matching_record_count': 1}
    assert aligned_point_name(['a', 'b'], [11, 22], match)['native_ahtb_key'] == '0000000000000016'
    terminal = aligned_point_name(['a', 'b', TERMINAL_LABEL], [11, 22, 33], match)
    assert terminal['label_alignment'] == 'one_exact_terminal_sentinel' and terminal['table_label_ordinal'] == 1
    for names in (['a', 'b', 'similar_max'], ['a', TERMINAL_LABEL, 'b'], ['a', 'b', 'extra', TERMINAL_LABEL]):
        denied = aligned_point_name(names, list(range(len(names))), match)
        assert denied['label_alignment'] == 'unverified' and 'native_ahtb_key' not in denied
    assert 'native_ahtb_key' not in aligned_point_name(['a', 'b', TERMINAL_LABEL], [11, 22, 22], match)
    assert 'native_ahtb_key' not in aligned_point_name(['a', 'b'], [11, 22], match | {'exact_dat_ordinal': None,
                                                                                    'matching_record_count': 2})
    print('Synthetic carrier, title uniqueness, equal counts, and explicit terminal sentinel checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--align', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        try:
            print(json.dumps(probe(align=args.align), allow_nan=False), flush=True)
        except (IndexError, KeyError, OSError, RuntimeError, TypeError, ValueError, struct.error) as error:
            reason = str(error) if isinstance(error, source.PacketError) else None
            print(json.dumps({'violet_poco_ymap_point_name_failed': type(error).__name__, 'reason': reason}), flush=True)
            raise SystemExit(1) from None
