"""Select one exact Mother template by original Violet archive read coverage."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from time import monotonic

from story_avatar_player_template import checked_tokens
from violet_scene_bedroom_mother_actor import (
    ACTOR_TYPES, CLASS, EVENT_SHA, MEMBER_KEY, MEMBER_SHA, MEMBER_SIZE, MOTHER, SCRIPT, catalogue_path, direct_strings,
)
from violet_scene_bedroom_owner_probe import (
    Archive, DATA, IMAGE, MiB, RUN, TRACE_LIMIT, WINDOW, _Budget, archive_members, bounded, fnv, member_coverage,
    read_member, source_stamp, trace_rows,
)
from violet_scene_bedroom_render_closure import verify_source_index
from violet_scene_compose import object_graph
from violet_scene_dependencies import _Reader
from violet_scene_enrollment_attribution import PACK_ARCHIVE, PRIVATE, PROBE, json_input, verified_completion
from za_native_station_asset_identity import pack_was_read


ACTOR_SHA = '694a2497a02f8381b946bd734ae0489368881c14728757305438d33d12f48bf9'
UNNUMBERED = 'world/obj_template/parts/event/event_npc/tr0880_mother_/tr0880_mother.trsot'
VARIANTS = tuple(f'{UNNUMBERED.removesuffix(".trsot")}_{ordinal}.trsot' for ordinal in (0, 1))
PACK_CAP, TEMPLATE_CAP, NODE_CAP, LITERAL_CAP = 4 * MiB, 128 * 1024, 64, 32
RESOURCES = {'trmdl': 'model', 'trskl': 'skeleton', 'tranm': 'animation', 'tracp': 'animation',
             'hx': 'script', 'lua': 'script', 'luac': 'script', 'blua': 'script'}
RESOURCE_NAME = re.compile(r'(?:\.\./){0,8}(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.[a-z0-9]{2,8}')
ACTOR_NAME = re.compile(r'(?:[A-Za-z0-9_-]+/)*tr0880[A-Za-z0-9_-]*', re.I)


def accepted_pointer():
    raw, _ = bounded(DATA / 'violet-native-bedroom-mother-actor-01.json', 128 * 1024)
    if sha256(raw).hexdigest() != ACTOR_SHA:
        raise ValueError('bedroom_mother_template_actor_receipt_sha_changed')
    actor = json.loads(raw)
    member = actor['member']
    lineage = actor['script_lineage']
    if (actor['accepted_event_receipt_sha256'] != EVENT_SHA or actor['source_unchanged'] is not True
            or (member['member_hash'], member['decoded_size_declared'], member['decoded_sha256'])
            != (f'{MEMBER_KEY:016x}', MEMBER_SIZE, MEMBER_SHA) or fnv(actor['logical_path']) != MEMBER_KEY
            or actor['script_slots'].get('1') != CLASS.decode('ascii') or set(actor['script_slots'].values()) != {MOTHER, CLASS.decode('ascii')}
            or lineage[-1] != {'node_path': actor['script_node_path'], 'type': SCRIPT.decode('ascii')}):
        raise ValueError('bedroom_mother_template_exact_script_lineage_changed')
    parents = {tuple(row['node_path']): row['type'] for row in lineage[:-1] if row['type'].encode('ascii') in ACTOR_TYPES}
    matches = [row for row in actor['direct_asset_pointers'] if row['logical_path_candidate'] == UNNUMBERED
               and row['slot'] == 2 and row['scope'] == 'nested' and row['literal'].startswith('../')
               and parents.get(tuple(row['node_path'])) == row['type']]
    if (len(matches) != 1 or matches[0]['catalogue_owners'] or matches[0]['unique_indexed_catalogue_owner'] is not False
            or catalogue_path(actor['logical_path'], matches[0]['literal']) != UNNUMBERED):
        raise ValueError('bedroom_mother_template_slot_two_pointer_changed')
    return matches[0]


def original_trace(archive_size):
    control = Path(__file__).with_name('story-violet-reference-first-field-01.json').resolve()
    profile = PRIVATE / 'runs/paldea-violet-reference-first-field-01/profile.json'
    trace = verified_completion(json_input(RUN / 'receipt.json'), json_input(profile), json_input(PROBE / 'receipt.json'),
                                json_input(control), RUN, 'first-field-01', 16780)
    raw, _ = bounded(RUN / 'romfs-reads.log', TRACE_LIMIT)
    if sha256(raw).hexdigest() != trace['trace_sha256']:
        raise ValueError('bedroom_mother_template_original_trace_digest_changed')
    reads = []
    for ordinal, (subject, start, width, millis) in enumerate(trace_rows(BytesIO(raw)), 1):
        if subject != PACK_ARCHIVE.encode('ascii') or not width or start + width > archive_size:
            raise ValueError('bedroom_mother_template_original_trace_row_changed')
        reads.append((ordinal, start, start + width, millis))
    if len(reads) != trace['successful_reads']:
        raise ValueError('bedroom_mother_template_original_trace_count_changed')
    return reads, trace['trace_sha256']


def candidate_rows(archive, owners, reads, *, variants=VARIANTS, include_bedroom_entry=True):
    rows = []
    for path in variants:
        key = fnv(path)
        names = owners[key]
        candidates = []
        for owner in names:
            interval = archive.packs.get(fnv(owner))
            candidates.append({'owner': owner, 'indexed_range': interval,
                               'original_trace_pack_overlap': pack_was_read(interval, reads)})
        row = {'logical_path': path, 'member_hash': f'{key:016x}', 'catalogue_candidates': candidates}
        rows.append(row)
        if not candidates:
            row['status'] = 'no_exact_catalogue_owner'
            continue
        if any(item['indexed_range'] is None for item in candidates):
            row['status'] = 'unverified_owner_interval'
            continue
        observed = [item for item in candidates if item['original_trace_pack_overlap']]
        if not observed:
            row['status'] = 'no_owner_interval_observed_in_original_trace'
            continue
        if len(candidates) != 1:
            row['status'] = 'ambiguous_catalogue_owner_with_native_overlap'
            continue
        owner = observed[0]['owner']
        start, width = observed[0]['indexed_range']
        if not 0 < width <= PACK_CAP:
            row['status'] = 'observed_owner_outside_pack_read_bound'
            continue
        archive.read_pack(owner, maximum_width=PACK_CAP)
        metadata, _ = archive.member(owner, key, decode=False)
        if not metadata:
            row['status'] = 'catalogue_member_absent_from_exact_owner'
            continue
        in_owner = [read for read in reads if start <= read[1] < read[2] <= start + width]
        coverage = member_coverage(archive, owner, path, in_owner)
        row.update(member=metadata, complete_original_member_coverage=coverage)
        if include_bedroom_entry:
            row['coarse_bedroom_entry_coverage'] = member_coverage(
                archive, owner, path, [read for read in in_owner if WINDOW[0] < read[3] <= WINDOW[1]])
        if coverage:
            row['status'] = 'whole_encoded_member_observed'
        else:
            row['status'] = 'owner_observed_without_complete_member_coverage'
    return rows


def select_candidate(rows):
    verified = [row for row in rows if row['status'] == 'whole_encoded_member_observed']
    uncertain = {'unverified_owner_interval', 'ambiguous_catalogue_owner_with_native_overlap',
                 'observed_owner_outside_pack_read_bound', 'catalogue_member_absent_from_exact_owner'}
    if len(verified) == 1 and all(row['status'] not in uncertain for row in rows):
        return verified[0], 'one_observed_exact_member'
    return None, 'native_member_selection_ambiguous' if verified else 'no_whole_native_member_witness'


def template_graph(payload, budget):
    reader = _Reader(memoryview(payload), budget)
    root = reader.root
    direct = direct_strings(root).get(0, '') if len(root.slots) <= 16 else ''
    roots = [root.at] if direct.startswith('trinity_') else root.vector(4, 16, required=True)
    graph = object_graph(reader, roots)
    if not graph or len(graph) > NODE_CAP or not any(node[1] in ACTOR_TYPES for node in graph.values()):
        raise ValueError('bedroom_mother_template_typed_object_graph_refused')
    return reader, roots, graph


def typed_names(payload, budget):
    reader, roots, graph = template_graph(payload, budget)
    names = []
    for ordinal, (at, (_, label, start, size, _, _)) in enumerate(graph.items()):
        kind = label.decode('ascii', 'backslashreplace')
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{2,95}', kind):
            continue
        node = reader.table(at)
        outer = {slot: text for slot, text in direct_strings(node).items() if slot > 2} if len(node.slots) <= 16 else {}
        nested, tokens = {}, set()
        if 0 < size <= 8 * 1024:
            body = payload[start:start + size]
            tokens = checked_tokens(body, budget)
            try:
                table = _Reader(memoryview(body), budget).root
                if len(table.slots) <= 16:
                    nested = direct_strings(table)
            except ValueError:
                budget.check()
        for literal in sorted(tokens | set(outer.values()) | set(nested.values())):
            role = RESOURCES.get(literal.rsplit('.', 1)[-1]) if RESOURCE_NAME.fullmatch(literal) else None
            if role is None and (ACTOR_NAME.fullmatch(literal) or label == SCRIPT and literal == CLASS.decode('ascii')):
                role = 'actor_or_class_identifier'
            if role is None:
                continue
            fields = {scope: [slot for slot, text in sorted(values.items()) if text == literal]
                      for scope, values in (('outer', outer), ('nested', nested))}
            names.append({'node_ordinal': ordinal, 'node_type': kind, 'name': literal, 'resource_role_from_spelling': role,
                          'direct_string_slots': fields, 'length_prefixed_type_local_witness': literal in tokens})
    if len(names) > LITERAL_CAP:
        raise ValueError('bedroom_mother_template_typed_reference_bound')
    return {'root_types': [graph[at][1].decode('ascii', 'backslashreplace') for at in roots],
            'reachable_nodes': len(graph), 'typed_resource_witnesses': names}


def main():
    pointer = accepted_pointer()
    verify_source_index()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 14
    keys = {fnv(path) for path in (UNNUMBERED, *VARIANTS)}
    if len(keys) != 3:
        raise ValueError('bedroom_mother_template_candidate_hash_collision')
    owners = archive_members(IMAGE, before[0], keys, budget)
    if owners[fnv(UNNUMBERED)]:
        raise ValueError('bedroom_mother_template_unnumbered_catalogue_changed')
    details = None
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        reads, trace_sha = original_trace(archive.end - archive.start)
        variants = candidate_rows(archive, owners, reads)
        selected, status = select_candidate(variants)
        if selected:
            expected = selected['member']
            entry, payload, error = read_member(archive, expected['pack'], int(selected['member_hash'], 16), TEMPLATE_CAP)
            if (error or len(payload) != expected['decoded_size_declared']
                    or {key: entry[key] for key in expected} != expected
                    or expected['encoded_bytes'] != selected['complete_original_member_coverage']['encoded_size']):
                status = 'observed_member_decode_refused'
            else:
                selected['decoded_member'] = entry
                try:
                    details = typed_names(payload, budget)
                except ValueError as error:
                    budget.check()
                    status = 'decoded_member_typed_graph_refused'
                    selected['typed_graph_refusal'] = str(error) if re.fullmatch('[a-z_]{4,100}', str(error)) else None
    if source_stamp(IMAGE) != before:
        raise ValueError('bedroom_mother_template_source_changed_during_probe')
    report = {'accepted_actor_receipt_sha256': ACTOR_SHA, 'typed_unnumbered_pointer': pointer, 'native_run': RUN.name,
              'native_completion_verified': True, 'original_trace_sha256': trace_sha,
              'coarse_bedroom_entry_window_ms': WINDOW, 'variants': variants, 'selection_status': status,
              'selected_path': selected['logical_path'] if selected else None,
              'decoded_members': int(bool(selected and 'decoded_member' in selected)), 'template': details,
              'source_unchanged': True, 'native_model_activation_or_pose_verified': False}
    with (DATA / 'violet-native-bedroom-mother-template-01.json').open('x', encoding='utf-8') as out:
        json.dump(report, out, indent=2)
        out.write('\n')
    print(json.dumps({'selection_status': status, 'decoded_members': report['decoded_members'],
                      'typed_resource_witnesses': len(details['typed_resource_witnesses']) if details else 0}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'violet_bedroom_mother_template_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
