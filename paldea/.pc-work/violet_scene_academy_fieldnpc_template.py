"""Join the exact Academy actor template pointer or its numbered leaves to native lobby traces."""

from argparse import ArgumentParser
from hashlib import sha256
import json
import re
import struct
from time import monotonic

from violet_academy_boot_placement_owners import FRAME, LOBBY, LOBBY_FRAME_SHA, LOBBY_SHA, sealed_boot
from violet_estate_reminder_owner import capture_cut
from violet_opening_yard_owners import checked_replay
from violet_retained_field_owners import fingerprints
from violet_scene_academy_return_anchor import EVENT_META, EVENT_PATH, EVENT_RECEIPT, EVENT_SHA, INDEX_SHA, verify_academy_source_index
from violet_scene_bedroom_mother_template import PACK_CAP, TEMPLATE_CAP, template_graph
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_enrollment_attribution import IMAGE, PACK_ARCHIVE, PRIVATE, PROBE, STOCK_BUILD_ID, bounded, json_input, require
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_station_asset_identity import covered_member, member_coverage


ACTOR_JOB = 'paldea-violet-academy-fieldnpc-owner-01'
ACTOR_SHA = '66ca574219360d00a506d82cf730517923895c9ea2b6172e9ac41a0c978f4e15'
PATH = 'world/obj_template/parts/event/event_npc/tr0810_middlef_/tr0810_middlef.trsot'
KEY = fnv(PATH)
UNNUMBERED_JOB = 'paldea-violet-academy-fieldnpc-template-01'
UNNUMBERED_SHA = '373330a131aed791c2c90fc71a1084601afec9d8e1dde8f354f5562d44772aeb'
NUMBERED_PATHS = tuple(f'{PATH.removesuffix(".trsot")}_{ordinal}.trsot' for ordinal in (0, 1))
OBSERVED_MEMBER = 'whole_encoded_member_observed'
CHECKPOINT = 'bedroom-route-academy-lobby-save-01'
DESK = 'bedroom-route-academy-lobby-desk-01'
DESK_PIN = ('54def7ee131f352084a63afa9a2bf00f3a4b79e10df58d2c3f12d617c99fddbf',
            'f0a070b202f99713ae1875a7cbd4526fcad778e44a974727f09a27700de26701', 691, CHECKPOINT)
BEFORE_A = ('f04080.png', '5257d8ca3d298df1bcf08880d57338b684d6014e80cdea73245bd8cfcac1c078')
AFTER_A = ('f04680.png', '21f5d60ba95dd871ba35bafc01d32742479bfa74fbb279adc15994a803aa317d')
DESK_SCRIPT = ['2100 A 10', '3950 LSTICK 0 28000 110', '4320 A 10']


def authenticated_actor():
    run = PRIVATE / 'runs' / ACTOR_JOB
    raw, _ = bounded(run / 'child.log', 16 * 1024)
    profile, actor = json_input(run / 'profile.json'), json.loads(raw)
    require(sha256(raw).hexdigest() == ACTOR_SHA and (profile['label'], profile['status'], profile['exit_code']) == (ACTOR_JOB, 'passed', 0)
            and profile['lease_released'] is True and profile['all_children_exited'] is True
            and (actor['kind'], actor['status'], actor['logical_path'], actor['accepted_event_receipt_sha256'])
            == ('violet_original_academy_fieldnpc_owner', 'one_direct_template_path', EVENT_PATH, EVENT_RECEIPT)
            and actor['event_member'] == dict(EVENT_META, decoded_sha256=EVENT_SHA)
            and actor['owner'] == {'node_path': [0], 'component_type': 'trinity_ObjectTemplate',
                                   'script_is_direct_child': True, 'slot0_identifier': 'tr0810_middlef'}
            and actor['script'] == {'node_path': [0, 9], 'component_type': 'trinity_ScriptComponent', 'nested_script_slot': 0,
                                    'script_reference': 'script/source/main/field/behaviour/FieldNpc.hx',
                                    'slot1_class_identifier': 'C672C3EA3AD5F8F24'}
            and actor['template'] == {'nested_slot': 2, 'logical_path_candidate': PATH},
            'academy_fieldnpc_template_actor_source_changed')


def authenticated_unnumbered():
    run = PRIVATE / 'runs' / UNNUMBERED_JOB
    raw, _ = bounded(run / 'child.log', 16 * 1024)
    profile, report = json_input(run / 'profile.json'), json.loads(raw)
    require(sha256(raw).hexdigest() == UNNUMBERED_SHA
            and (profile['label'], profile['status'], profile['exit_code']) == (UNNUMBERED_JOB, 'passed', 0)
            and profile['lease_released'] is True and profile['all_children_exited'] is True
            and (report['kind'], report['logical_path'], report['member_hash'], report['actor_receipt_sha256'],
                 report['source_index_sha256'], report['status'], report['catalogue_match_count'],
                 report['owner_packs_opened'], report['member_payloads_decoded'])
            == ('violet_original_academy_fieldnpc_template_delivery', PATH, f'{KEY:016x}', ACTOR_SHA, INDEX_SHA,
                'no_exact_catalogue_owner', 0, 0, 0), 'academy_fieldnpc_template_unnumbered_receipt_changed')


def reviewed_reads():
    probe = json_input(PROBE / 'receipt.json')
    require((probe['kind'], probe['stock_build'], probe['trace_subject'], probe['stock_inputs_unchanged'])
            == ('violet_reference_pack_trace_relink', STOCK_BUILD_ID, PACK_ARCHIVE, True), 'academy_fieldnpc_template_probe_changed')
    lobby, raw_lobby, lobby_cut = sealed_boot(LOBBY, LOBBY_SHA, LOBBY_FRAME_SHA,
        'violet_native_reference_resume_academy_lobby', 630, CHECKPOINT, probe)
    desk, raw_desk, stat = checked_replay(DESK, DESK_PIN, fingerprints())
    expected = [{'input': event, 'tick': tick, 'present': tick}
                for tick, event in ((2100, 'A'), (3950, 'LSTICK 0 28000'), (4320, 'A'))]
    require(desk['baseline'] == {'run': LOBBY, 'receipt_sha256': LOBBY_SHA, 'frame': FRAME,
                                 'frame_sha256': LOBBY_FRAME_SHA, 'checkpoint': CHECKPOINT}
            and desk['bound_sha256'] == lobby['bound_sha256'] and lobby['bound_sha256']['source_romfs_index'] == INDEX_SHA
            and desk['scheduled_inputs'] == DESK_SCRIPT and desk['observed_inputs'] == expected
            and lobby['observed_inputs'] == expected[:1] and desk['archive_trace']['probe_sha256'] == probe['probe_sha256'],
            'academy_fieldnpc_template_desk_input_or_baseline_changed')
    before, after = (capture_cut(DESK, desk, stat, frame) for frame in (BEFORE_A, AFTER_A))
    require(0 < before < after <= 180_000, 'academy_fieldnpc_template_desk_frame_order_changed')
    initial = [(i, at, at + width, ms) for i, (_, at, width, ms) in enumerate(raw_lobby, 1)]
    desk_reads = [(i, at, at + width, ms) for i, at, width, ms in raw_desk]
    views = {'continue_through_f03780': initial,
             'desk_through_f04680': [row for row in desk_reads if row[3] <= after],
             'desk_prefix_through_f04080': [row for row in desk_reads if row[3] <= before],
             'desk_f04080_to_f04680_bracket': [row for row in desk_reads if before < row[3] <= after]}
    return views, [lobby_cut, before, after], {'continue': lobby['archive_trace']['trace_sha256'], 'desk': DESK_PIN[1]}


def owner_delivery(span, views):
    start, width = span
    end = start + width
    contained, proof = {}, {}
    for phase, reads in views.items():
        rows = [row for row in reads if start <= row[1] < row[2] <= end]
        contained[phase] = rows
        whole = covered_member(rows, start, width)
        proof[phase] = {'contained_read_count': len(rows), 'whole_owner_coverage': bool(whole),
                        'exact_whole_owner_read_ordinals': [i for i, lo, hi, _ in rows if (lo, hi) == (start, end)]}
    return proof, contained


def inspect_owner(archive, owner, path, views):
    span = archive.packs.get(fnv(owner))
    if span is None or not 0 < span[1] <= PACK_CAP:
        return {'owner': owner, 'indexed_owner_span': span, 'status': 'unique_owner_span_missing_or_outside_bound'}
    delivery, contained = owner_delivery(span, views)
    report = {'owner': owner, 'indexed_owner_span': span, 'native_owner_delivery': delivery}
    if not any(contained.values()):
        return dict(report, status='no_exact_owner_reads_in_reviewed_controls')
    data, _, _ = archive.read_pack(owner, maximum_width=span[1])
    key = fnv(path)
    meta, _ = archive.member(owner, key, decode=False)
    report['owner_packs_opened'] = 1
    if meta is None:
        return dict(report, status='catalogue_member_absent_from_owner_pack')
    cover = {phase: member_coverage(archive, owner, path, reads) for phase, reads in contained.items()}
    require(meta['member_hash'] == f'{key:016x}' and meta['pack'] == owner
            and all(item is None or item['encoded_size'] == meta['encoded_bytes'] for item in cover.values()),
            'academy_fieldnpc_template_encoded_member_width_changed')
    report.update(member=meta, native_encoded_member_delivery=cover)
    if any(item['whole_owner_coverage'] for item in delivery.values()) or any(cover.values()):
        report['source_owner_sha256'] = sha256(data).hexdigest()
    return dict(report, status=OBSERVED_MEMBER if any(cover.values()) else 'whole_encoded_member_not_observed')


def decode_template(archive, path, report, budget):
    require(report['status'] == OBSERVED_MEMBER, 'academy_fieldnpc_template_whole_delivery_missing')
    owner, meta = report['owner'], report['member']
    opened, total = tuple(archive.opened), archive.total_read
    entry, payload, refusal = read_member(archive, owner, fnv(path), TEMPLATE_CAP)
    require(entry is not None and all(entry.get(field) == value for field, value in meta.items())
            and owner in opened and (tuple(archive.opened), archive.total_read) == (opened, total),
            'academy_fieldnpc_template_member_metadata_changed')
    if refusal or payload is None:
        return dict(report, status='whole_encoded_member_observed_decode_refused', decode_refusal=refusal)
    require(0 < len(payload) == entry['decoded_size_declared'] <= TEMPLATE_CAP, 'academy_fieldnpc_template_one_member_scope_changed')
    report.update(member=entry, member_payloads_decoded=1)
    try:
        _, roots, graph = template_graph(payload, budget)
    except ValueError:
        budget.check()
        return dict(report, status='whole_encoded_member_observed_typed_graph_withheld')
    return dict(report, status='whole_encoded_member_observed_typed_template',
                descriptor_root_types=[graph[at][1].decode('ascii', 'backslashreplace') for at in roots],
                descriptor_reachable_nodes=len(graph))


def inspect_numbered(archive, owners, views, budget):
    require(all(len(owners[fnv(path)]) <= 1 for path in NUMBERED_PATHS), 'academy_fieldnpc_template_numbered_owner_ambiguous')
    rows = []
    for path in NUMBERED_PATHS:
        key = fnv(path)
        names = owners[key]
        detail = inspect_owner(archive, names[0], path, views) if names else {'status': 'no_exact_catalogue_owner'}
        rows.append(dict(detail, logical_path=path, member_hash=f'{key:016x}', catalogue_match_count=len(names)))
    result = {'numbered_candidates': rows, 'selected_logical_path': None, 'member_payloads_decoded': 0}
    if any(row['status'] in ('unique_owner_span_missing_or_outside_bound', 'catalogue_member_absent_from_owner_pack') for row in rows):
        return dict(result, status='numbered_rival_delivery_unverified')
    observed = [row for row in rows if row['status'] == OBSERVED_MEMBER]
    if len(observed) != 1:
        return dict(result, status='multiple_whole_numbered_members_observed' if observed else 'no_whole_numbered_member_observed')
    selected, = observed
    path = selected['logical_path']
    descriptor = decode_template(archive, path, selected, budget)
    return dict(result, selected_logical_path=path, selected=descriptor, status=descriptor['status'],
                member_payloads_decoded=descriptor.get('member_payloads_decoded', 0))


def main(*, numbered=False):
    authenticated_actor()
    if numbered:
        authenticated_unnumbered()
    verify_academy_source_index()
    views, cuts, trace_sha = reviewed_reads()
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 12
    keys = {fnv(path) for path in NUMBERED_PATHS} if numbered else {KEY}
    if numbered:
        require(len(keys) == 2 and KEY not in keys, 'academy_fieldnpc_template_numbered_key_collision')
    owners = archive_members(IMAGE, stamp[0], keys, budget)
    report = {'kind': 'violet_original_academy_fieldnpc_template_delivery', 'actor_receipt_sha256': ACTOR_SHA,
              'logical_path': PATH, 'member_hash': f'{KEY:016x}', 'catalogue_match_count': len(owners.get(KEY, ())),
              'source_index_sha256': INDEX_SHA, 'reviewed_trace_sha256': trace_sha,
              'coarse_png_write_cut_ms': cuts, 'time_basis': 'trace creation to PNG write approximation',
              'owner_packs_opened': 0, 'member_payloads_decoded': 0,
              'live_desk_dispatch_or_region_activation_verified': False}
    if numbered:
        report.update(kind='violet_original_academy_fieldnpc_numbered_template_delivery', unnumbered_negative_sha256=UNNUMBERED_SHA,
                      numbered_catalogue_matches={path: len(owners[fnv(path)]) for path in NUMBERED_PATHS})
        if any(len(names) > 1 for names in owners.values()):
            report['status'] = 'ambiguous_numbered_catalogue_owner'
        elif not any(owners.values()):
            report['status'] = 'no_exact_numbered_catalogue_owner'
        else:
            with IMAGE.open('rb') as stream:
                archive = Archive(IMAGE, stream, budget)
                report.update(inspect_numbered(archive, owners, views, budget))
                report['owner_packs_opened'] = len(archive.opened)
                require(len(archive.opened) <= 2 and archive.total_read <= 2 * PACK_CAP,
                        'academy_fieldnpc_template_numbered_owner_budget_exceeded')
    elif len(owners[KEY]) == 1:
        with IMAGE.open('rb') as stream:
            archive = Archive(IMAGE, stream, budget)
            delivery = inspect_owner(archive, owners[KEY][0], PATH, views)
            report.update(decode_template(archive, PATH, delivery, budget) if delivery['status'] == OBSERVED_MEMBER else delivery)
            require(len(archive.opened) <= 1 and archive.total_read <= PACK_CAP, 'academy_fieldnpc_template_owner_budget_exceeded')
    else:
        report['status'] = 'ambiguous_exact_catalogue_owner' if owners[KEY] else 'no_exact_catalogue_owner'
    require(source_stamp(IMAGE) == stamp, 'academy_fieldnpc_template_source_changed')
    print(json.dumps(report, allow_nan=False), flush=True)


def self_test():
    from unittest.mock import patch

    reads = {'continue': [(1, 100, 112, 45), (2, 112, 116, 46)],
             'before': [(3, 100, 107, 110)], 'after': [(4, 107, 116, 120)],
             'desk_total': [(3, 100, 107, 110), (4, 107, 116, 120)],
             'exact': [(5, 100, 116, 90)], 'enclosing': [(6, 90, 120, 100)]}
    proof, contained = owner_delivery((100, 16), reads)
    assert proof['continue']['whole_owner_coverage'] and proof['desk_total']['whole_owner_coverage']
    assert not proof['before']['whole_owner_coverage'] and not proof['after']['whole_owner_coverage']
    assert proof['exact']['exact_whole_owner_read_ordinals'] == [5] and not proof['continue']['exact_whole_owner_read_ordinals']
    assert not contained['enclosing'] and not proof['enclosing']['whole_owner_coverage']

    keys = tuple(map(fnv, NUMBERED_PATHS))
    owners = {keys[0]: ['fixture_0'], keys[1]: ['fixture_1']}
    with patch(f'{__name__}.decode_template', return_value={'status': 'typed_fixture', 'member_payloads_decoded': 1}) as decode:
        def run(*statuses):
            with patch(f'{__name__}.inspect_owner', side_effect=[{'status': status} for status in statuses]):
                return inspect_numbered(None, owners, {}, _Budget())

        assert run(OBSERVED_MEMBER, 'whole_encoded_member_not_observed')['selected_logical_path'] == NUMBERED_PATHS[0]
        decode.assert_called_once()
        decode.reset_mock()
        assert run(OBSERVED_MEMBER, OBSERVED_MEMBER)['status'] == 'multiple_whole_numbered_members_observed'
        assert run('whole_encoded_member_not_observed', 'whole_encoded_member_not_observed')['status'] == 'no_whole_numbered_member_observed'
        assert run(OBSERVED_MEMBER, 'unique_owner_span_missing_or_outside_bound')['status'] == 'numbered_rival_delivery_unverified'
        decode.assert_not_called()
    print('Exact owner windows and single numbered selection passed, including ambiguous and missing coverage refusals.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--self-test', action='store_true')
    modes.add_argument('--numbered', action='store_true')
    try:
        args = parser.parse_args()
        self_test() if args.self_test else main(numbered=args.numbered)
    except (IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'violet_academy_fieldnpc_template_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
