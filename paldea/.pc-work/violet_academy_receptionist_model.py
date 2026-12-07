"""Verify the original receptionist model path and its direct renderer references."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import PurePosixPath
import re
from time import monotonic

from story_avatar_model_probe import descriptor_refs
from violet_academy_receptionist_source import ACTOR, PHASES
from violet_mother_model_paths import FOLDER, MODELS, MODEL_LABEL, TEMPLATE_RECEIPT_SHA
from violet_mother_model_root import PROOF_SHA as MOTHER_PATH_SHA, accepted_model
from violet_scene_academy_fieldnpc_template import ACTOR_SHA, reviewed_reads
from violet_scene_academy_return_anchor import INDEX_SHA, verify_academy_source_index
from violet_scene_academy_render_closure import exact_encoded_sha
from violet_scene_dependencies import Archive, MiB, _Budget, archive_members, fnv
from violet_scene_enrollment_attribution import IMAGE, PRIVATE, bounded, json_input, require
from violet_scene_room_family import read_member
from violet_scene_stage import asset_path, source_stamp
from za_native_station_asset_identity import member_coverage, pack_was_read


SOURCE_JOB = 'paldea-violet-academy-receptionist-source-01'
SOURCE_SHA = '6186acdabe88b1dca935aa50c8f1261a9835a75c6e06a9e6f7d562592ba59473'
PLACEMENT_SHA = '057db3a2c7238650a89683d6c43b33687a3a3161212716b228ac26c640d8f234'
TOKEN = 'tr0810_00_00_race00'
ROLES = {'.trmsh': 'mesh', '.trmtr': 'material', '.trskl': 'skeleton'}
MODEL_CAP, OWNER_CAP, TOTAL_CAP = 8192, 16 * MiB, 24 * MiB


def accepted_source():
    run = PRIVATE / 'runs' / SOURCE_JOB
    raw, _ = bounded(run / 'child.log', 24 * 1024)
    report, profile = json.loads(raw), json_input(run / 'profile.json')
    event = report['event']
    creation = event['creation']
    place = event['event_local_placement']
    require(sha256(raw).hexdigest() == SOURCE_SHA
            and (profile['label'], profile['status'], profile['exit_code']) == (SOURCE_JOB, 'passed', 0)
            and profile['lease_released'] is True and profile['all_children_exited'] is True
            and (report['kind'], report['actor'], report['fieldnpc_owner_sha256'], report['source_index_sha256']) == (
                'violet_academy_receptionist_visual_source', ACTOR, ACTOR_SHA, INDEX_SHA)
            and event['root_node_path'] == [0] and event['fieldnpc_node_path'] == [0, 9]
            and (place['status'], place['entity_data_bytes'], place['entity_sha256'], place['stored_srt_fields']) == (
                'native_scene_object_local_srt', 152, PLACEMENT_SHA, ['scale', 'rotation', 'translation'])
            and all(place[key] is True for key in ('translation_stored_nonzero', 'scale_is_stored_identity',
                                                    'rotation_is_stored_identity'))
            and creation['component_present'] is True and creation['exact_family_labels'] == [TOKEN]
            and all(report['numbered_template'][key] == value for key, value in creation.items())
            and report['exact_family_named_render_owners'] == [] and report['renderer_member_payloads_opened'] == 0,
            'receptionist_exact_source_receipt_changed')
    return report['native_trace_sha256']


def candidates(token):
    match = re.fullmatch(r'(tr0810_[0-9]{2})_[0-9]{2}_race[0-9]{2}', token)
    require(match is not None, 'receptionist_appearance_token_shape_changed')
    folder = PurePosixPath(FOLDER).parent / ACTOR
    layouts = [PurePosixPath(path).parent.relative_to(FOLDER) for path in MODELS]
    require(PurePosixPath(MODELS[0]).stem == MODEL_LABEL and layouts == [PurePosixPath('.'), PurePosixPath('model')],
            'receptionist_same_title_model_layout_changed')
    return [str(folder / layout / f'{stem}.trmdl') for stem in (token, match[1]) for layout in layouts]


def inspect_hit(archive, base, traces):
    owners = base['catalogue_owners']
    if len(owners) != 1:
        return dict(base, status='ambiguous_directory_owner' if owners else 'no_exact_directory_owner')
    owner, = owners
    span = archive.packs.get(fnv(owner))
    if span is None:
        return dict(base, status='owner_missing_from_archive_index')
    base = dict(base, owner_range=span)
    if not all(pack_was_read(span, trace) for trace in traces.values()):
        return dict(base, status='owner_without_overlap_in_both_lobby_traces')
    if not 0 < span[1] <= OWNER_CAP or (owner not in archive.opened and archive.total_read + span[1] > TOTAL_CAP):
        return dict(base, status='known_live_owner_outside_read_bound')
    archive.read_pack(owner, maximum_width=OWNER_CAP)
    key, path = int(base['member_hash'], 16), base['logical_path']
    entry, _ = archive.member(owner, key, decode=False)
    if entry is None or entry['pack'] != owner or entry['member_hash'] != base['member_hash']:
        return dict(base, status='exact_owner_member_metadata_refused')
    proof = {phase: member_coverage(archive, owner, path, trace) for phase, trace in traces.items()}
    complete = all(row and row['encoded_size'] == entry['encoded_bytes'] for row in proof.values())
    return dict(base, member=entry, native_coverage=proof,
                status='covered_in_both_lobby_traces' if complete else 'complete_member_delivery_not_established')


def choose_row(rows):
    finite_negative = {'no_exact_directory_owner', 'owner_without_overlap_in_both_lobby_traces',
                       'complete_member_delivery_not_established'}
    covered = [row for row in rows if row['status'] == 'covered_in_both_lobby_traces']
    if len(covered) == 1 and all(row is covered[0] or row['status'] in finite_negative for row in rows):
        return covered[0]
    return None


def model_links(archive, row, image_size, traces, budget):
    path, meta = row['logical_path'], row['member']
    owner = meta['pack']
    if not 0 < meta['decoded_size_declared'] <= MODEL_CAP or meta['encoding'] not in ('stored', 'oodle'):
        return {'status': 'one_model_descriptor_outside_codec_or_size_bound', 'model_payloads_decoded': 0}
    entry, payload, refused = read_member(archive, owner, fnv(path), MODEL_CAP)
    require(payload is not None and not refused and all(entry[key] == value for key, value in meta.items()),
            'receptionist_exact_model_decode_refused')
    shape, refs = descriptor_refs(payload, path, budget)
    declared = []
    for ref in refs:
        literal = ref['literal']
        role = ROLES.get(PurePosixPath(literal).suffix)
        if role is None:
            continue
        resolved = asset_path(literal if literal.startswith('chara/') else str(PurePosixPath(path).parent / literal))
        require(resolved.startswith('chara/'), 'receptionist_model_dependency_outside_chara')
        declared.append({'logical_path': resolved, 'literal': literal, 'role': role, 'evidence': ref['evidence'],
                         'root_string_slots': ref['root_string_slots']})
    keys = {fnv(item['logical_path']) for item in declared}
    require(0 < len(declared) == len(keys) <= 12 and fnv(path) not in keys and shape['mesh_reference_count'] > 0,
            'receptionist_model_direct_role_shape_refused')
    owners = archive_members(IMAGE, image_size, keys, budget)
    for item in declared:
        key = fnv(item['logical_path'])
        item.update(member_hash=f'{key:016x}', catalogue_owners=owners[key])
        if owners[key] == [owner]:
            item['same_owner_native_coverage'] = {phase: member_coverage(archive, owner, item['logical_path'], trace)
                                                  for phase, trace in traces.items()}
    return {'status': 'one_verified_model_with_direct_links', 'model_payloads_decoded': 1,
            'member': entry, 'encoded_sha256': exact_encoded_sha(archive, owner, path, entry),
            'descriptor_shape': shape, 'dependencies': declared}


def main():
    expected = accepted_source()
    accepted_model()
    verify_academy_source_index()
    views, _, trace_sha = reviewed_reads()
    require(trace_sha == expected, 'receptionist_exact_native_trace_pair_changed')
    traces = {phase: views[phase] for phase in PHASES}
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 22
    paths = candidates(TOKEN)
    keys = {fnv(path): path for path in paths}
    require(len(keys) == len(paths) == 4, 'receptionist_exact_model_key_count_changed')
    directory = archive_members(IMAGE, stamp[0], keys, budget)
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        rows = [inspect_hit(archive, {'logical_path': path, 'member_hash': f'{key:016x}',
                                      'catalogue_owners': directory[key]}, traces) for key, path in keys.items()]
        selected = choose_row(rows)
        model = model_links(archive, selected, stamp[0], traces, budget) if selected else {
            'status': 'no_unambiguous_whole_delivered_model', 'model_payloads_decoded': 0}
        opened, read_bytes = len(archive.opened), archive.total_read
    require(source_stamp(IMAGE) == stamp, 'receptionist_original_source_changed')
    print(json.dumps({'kind': 'violet_academy_receptionist_model_preflight', 'source_receipt_sha256': SOURCE_SHA,
                      'same_title_mother_path_sha256': MOTHER_PATH_SHA, 'same_title_mother_template_sha256': TEMPLATE_RECEIPT_SHA,
                      'native_trace_sha256': trace_sha, 'placement_entity_sha256': PLACEMENT_SHA, 'appearance_token': TOKEN,
                      'candidate_paths': rows, 'selected_path': selected['logical_path'] if selected else None, 'model': model,
                      'owner_packs_opened': opened, 'owner_pack_bytes_read': read_bytes, 'dependency_payloads_decoded': 0,
                      'native_za_renderer_or_progression_verified': False}, allow_nan=False), flush=True)


def self_test():
    paths = candidates(TOKEN)
    assert len(paths) == len(set(paths)) == 4 and paths[0] == f'chara/model_tr/{ACTOR}/{TOKEN}.trmdl'
    assert paths[-1] == f'chara/model_tr/{ACTOR}/model/tr0810_00.trmdl'
    selected = {'logical_path': paths[2], 'status': 'covered_in_both_lobby_traces'}
    missing = {'status': 'no_exact_directory_owner'}
    assert choose_row([missing, selected, missing]) is selected
    assert choose_row([selected, selected]) is None
    assert choose_row([selected, {'status': 'known_live_owner_outside_read_bound'}]) is None
    try:
        candidates('tr0811_00_00_race00')
    except ValueError:
        pass
    else:
        raise AssertionError('The unrelated actor family passed')
    print('Exact path families and ambiguous or incomplete native owner refusal passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    try:
        self_test() if parser.parse_args().self_test else main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'violet_academy_receptionist_model_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
