"""Prepare the original Academy receptionist renderer files in private memory."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import PurePosixPath, PureWindowsPath
import re
from time import monotonic

from violet_academy_receptionist_catalogue import RECEPTIONIST, canonical_ref
from violet_academy_receptionist_model import PLACEMENT_SHA, TOKEN, inspect_hit
from violet_academy_receptionist_parts import PART, PRIOR_SHA as CATALOGUE_SHA, rooted_parts
from violet_academy_receptionist_source import PHASES
from violet_mother_model_closure import asset_candidates, material_links, mesh_links, rig_summary
from violet_scene_academy_fieldnpc_template import reviewed_reads
from violet_scene_academy_hotel_stage import decode_exact
from violet_scene_academy_return_anchor import verify_academy_source_index
from violet_scene_dependencies import Archive, MiB, _Budget, archive_members, fnv, index_romfs
from violet_scene_enrollment_attribution import IMAGE, PRIVATE, bounded, json_input, require
from violet_scene_stage import source_stamp
from za_native_trace_packs import INPUT


PRIOR = 'paldea-violet-academy-receptionist-parts-01'
PRIOR_SHA = '3ec25772b45afb274cb75b781638a0d11d38dc65eaf8b26a4b7dfb677327d595'
BASE = 'chara/model_cc_base/model/cc_base.trmdl'
FOLDER = 'chara/model_vr/tr0810_middlef'
MODELS = tuple(f'{FOLDER}/tr0810_00_{part}00.trmdl' for part in ('head', 'lwb', 'upb'))
MAPS = tuple(path.removesuffix('.trmdl') + '.trmmt' for path in MODELS)
HEAD_RIG = MODELS[0].removesuffix('.trmdl') + '.trskl'
PART_CAP = {'.ccdata': 16 << 10, '.ccdatam': 16 << 10, '.trmdl': 8 << 10, '.trmmt': 64 << 10,
            '.trmsh': 128 << 10, '.trmtr': 128 << 10, '.trskl': 256 << 10, '.trmbf': 8 * MiB,
            '.bntx': 8 * MiB}
FILE_CAP, BYTE_CAP = 128, 32 * MiB


def sealed_job(label, expected, cap=128 * 1024):
    run = PRIVATE / 'runs' / label
    raw, _ = bounded(run / 'child.log', cap)
    entry = json_input(run / 'profile.json')
    require(sha256(raw).hexdigest() == expected and (entry['label'], entry['status'], entry['exit_code']) == (label, 'passed', 0)
            and entry['all_children_exited'] is True and entry['lease_released'] is True,
            'receptionist_renderer_exact_released_source_changed')
    return json.loads(raw)


def authority():
    report = sealed_job(PRIOR, PRIOR_SHA)
    catalogue = sealed_job('paldea-violet-academy-receptionist-catalogue-01', CATALOGUE_SHA)
    require(report['kind'] == 'violet_academy_receptionist_exact_part_dependencies'
            and report['catalogue_receipt_sha256'] == CATALOGUE_SHA and report['selected_part']['logical_path'] == PART
            and report['part_structure']['status'] == 'bounded_rooted_part_references'
            and report['part_structure']['children_at_depth_bound'] == 0
            and report['model_descriptor_limit_withheld'] == 0
            and report['mesh_buffer_texture_rig_or_material_payloads_decoded'] == 0,
            'receptionist_renderer_exact_part_proof_changed')
    refs = {(tuple(tuple(edge) for edge in row['table_route']), row['field_slot']): row['logical_path']
            for row in report['part_structure']['references']}
    expected = {(((0, 0),), 2): BASE}
    for ordinal, (model, material_map) in enumerate(zip(MODELS, MAPS, strict=True), 1):
        expected[(((0, ordinal),), 2)] = model
        expected[(((0, ordinal),), 3)] = material_map
    require(refs == expected and len(report['part_structure']['references']) == len(expected),
            'receptionist_renderer_exact_part_selection_changed')
    descriptors = {row['logical_path']: row for row in report['direct_model_descriptors']}
    require(set(descriptors) == {BASE, *MODELS} and all(descriptors[path]['status'] == 'bounded_model_descriptor'
                                                      for path in MODELS), 'receptionist_renderer_model_roots_changed')
    variants = (report['selected_part'], catalogue['receptionist'])
    pins = {row['logical_path']: row for row in [*report['direct_part_members'], *report['model_dependency_metadata'], *variants]}
    require(set(pins) == {BASE, *MODELS, *MAPS, HEAD_RIG, PART, RECEPTIONIST, *(
                item['logical_path'] for path in MODELS for item in descriptors[path]['direct_references'])},
            'receptionist_renderer_exact_direct_closure_changed')
    return pins, descriptors, report['native_lobby_trace_sha256']


def checked_path(path):
    require(isinstance(path, str) and len(path) <= 170 and path.startswith(('chara/', 'texture/'))
            and re.fullmatch(r'(?:[A-Za-z0-9_-]+/)+[A-Za-z0-9_.-]+', path)
            and PurePosixPath(path).suffix in PART_CAP
            and not any(PureWindowsPath(part).is_reserved() for part in PurePosixPath(path).parts),
            'receptionist_renderer_unsafe_exact_path')
    return path


def checked_keys(paths):
    paths = set(map(checked_path, paths))
    keys = {fnv(path): path for path in paths}
    require(len(keys) == len(paths) <= FILE_CAP and len({path.casefold() for path in paths}) == len(paths),
            'receptionist_renderer_exact_path_alias_or_bound')
    return keys


def recipient_conflicts(files, existing, index, loose):
    existing_paths = {path.casefold() for path in existing}
    loose_paths = {path.casefold() for path in loose}
    return sorted(path for path in files if path.casefold() in existing_paths or path.casefold() in loose_paths
                  or index[fnv(path)])


def renderer_choices(literal, folder):
    # The verified Violet actor renderer treats a bare texture name as a sibling of its material.
    paths = [path for path in asset_candidates(literal, folder=folder) if '/' in path]
    require(bool(paths), 'receptionist_renderer_typed_reference_has_no_canonical_path')
    return paths


def collect(archive, trace, image_size, budget, pins, descriptors, proof):
    files, records, dependencies, used_bytes = {}, {}, {}, 0

    def lookup(groups):
        nonlocal used_bytes
        if not groups:
            return {}
        keys = checked_keys(path for choices in groups.values() for path in choices)
        directory = archive_members(IMAGE, image_size, keys, budget)
        resolved = {}
        for literal, choices in groups.items():
            proof['last_checked_path'] = choices[0]
            hits = [path for path in set(choices) if directory[fnv(path)]]
            require(len(hits) == 1 and len(directory[fnv(hits[0])]) == 1,
                    'receptionist_renderer_resource_directory_unresolved')
            resolved[literal] = hits[0]
        for path in sorted(set(resolved.values()) - files.keys()):
            key = fnv(path)
            row = inspect_hit(archive, {'logical_path': path, 'member_hash': f'{key:016x}',
                                       'catalogue_owners': directory[key]}, trace)
            proof['last_checked_path'] = path
            proof['last_delivery_status'] = row['status']
            require(row['status'] == 'covered_in_both_lobby_traces', 'receptionist_renderer_original_native_coverage_missing')
            known = pins.get(path)
            if known:
                require(row['catalogue_owners'] == known['catalogue_owners'] and tuple(row['owner_range']) == tuple(known['owner_range'])
                        and row['native_coverage'] == known['native_coverage']
                        and all(known['member'][key] == value for key, value in row['member'].items()),
                        'receptionist_renderer_pinned_original_member_changed')
            member = row['member'] | {'logical_path': path}
            if path in descriptors:
                member['decoded_sha256'] = descriptors[path]['member']['decoded_sha256']
            elif known and 'decoded_sha256' in known['member']:
                member['decoded_sha256'] = known['member']['decoded_sha256']
            cap = PART_CAP[PurePosixPath(path).suffix]
            require(len(files) < FILE_CAP and 0 < member['decoded_size_declared'] <= min(cap, BYTE_CAP - used_bytes),
                    'receptionist_renderer_exact_decoded_budget_refused')
            raw, digest = decode_exact(archive, member)
            files[path] = raw
            used_bytes += len(raw)
            records[path] = {'bytes': len(raw), 'sha256': digest, 'original_owner': row['member']['pack'],
                             'native_coverage': row['native_coverage']}
        return resolved

    lookup({path: [path] for path in pins})
    proof['completed_seed_files'] = len(files)
    role_refs = proof['typed_part_links'] = {}

    def expand(path):
        proof['last_checked_path'] = path
        raw = files[path]
        folder = PurePosixPath(path).parent.as_posix()
        if path.endswith('.trmsh'):
            mesh = mesh_links(raw, budget)
            require(not mesh['unresolved_mesh_material_parts'], 'receptionist_renderer_mesh_material_links_unresolved')
            refs = [mesh['buffer_literal']]
            role_refs[path] = {'mesh_part_names': mesh['material_part_names']}
        elif path.endswith('.trmtr'):
            material = material_links(raw, budget)
            require(not material['remaining_binding_refusals'], 'receptionist_renderer_typed_material_links_unresolved')
            refs = sorted({row['literal'] for row in material['typed_texture_bindings']})
            role_refs[path] = {'material_names': material['material_names'], 'typed_texture_count': len(refs)}
        elif path == BASE or path.endswith('.trmmt'):
            shape = rooted_parts(raw, path, budget)
            role_refs[path] = shape
            exact = {row['logical_path'] for row in shape['references']}
            require(all(PurePosixPath(item).suffix in PART_CAP for item in exact),
                    'receptionist_renderer_nested_part_resource_role_unresolved')
            return {(path, item): [item] for item in exact}
        else:
            return {}
        return {(path, literal): renderer_choices(literal, folder) for literal in refs}

    for path in MODELS:
        dependencies[path] = [edge['logical_path'] for edge in descriptors[path]['direct_references']]
    seen = set()
    for _ in range(3):
        frontier = sorted(files.keys() - seen)
        if not frontier:
            break
        choices = {}
        for path in frontier:
            choices.update(expand(path))
        seen.update(frontier)
        for (parent, _), target in lookup(choices).items():
            dependencies.setdefault(parent, []).append(target)
    require(files.keys() <= seen, 'receptionist_renderer_nested_dependency_depth_exceeded')
    base_rigs = [path for path in dependencies.get(BASE, []) if path.endswith('.trskl')]
    proof['shared_base_rig_links'] = base_rigs
    rig_names = {path: rig_summary(raw, budget) for path, raw in files.items() if path.endswith('.trskl')}
    proof['skeletons'] = rig_names
    # The two independently proved body parts have no self-contained rig.
    proof['complete_shared_rig_binding_verified'] = False
    proof['material_variant_selection_verified'] = False
    proof['base_model_rig_resource_catalogued'] = len(base_rigs) == 1 and base_rigs[0] in rig_names
    proof['material_map_original_bytes_preserved'] = all(path in files for path in MAPS)
    proof['original_model_parts'] = list(MODELS)
    proof['source_dependencies'] = {path: sorted(set(edges)) for path, edges in dependencies.items()}
    return files, records


def candidate(existing=()):
    """Return a metadata proof and disjoint read-only asset bytes for a future private mount."""
    pins, descriptors, expected_trace = authority()
    verify_academy_source_index()
    views, _, observed_trace = reviewed_reads()
    require(observed_trace == expected_trace, 'receptionist_renderer_original_lobby_trace_changed')
    trace = {phase: views[phase] for phase in PHASES}
    host = INPUT / 'za/romfs.bin'
    original_stamp, host_stamp = source_stamp(IMAGE), source_stamp(host)
    budget = _Budget()
    budget.deadline = monotonic() + 42
    proof = {'kind': 'violet_academy_receptionist_private_renderer_candidate', 'parts_receipt_sha256': PRIOR_SHA,
             'source_appearance_variant': TOKEN, 'source_entity_data_sha256': PLACEMENT_SHA,
             'native_actor_or_animation_verified': False, 'files_written': 0}
    try:
        with IMAGE.open('rb') as stream:
            archive = Archive(IMAGE, stream, budget)
            files, records = collect(archive, trace, original_stamp[0], budget, pins, descriptors, proof)
            proof['original_owner_read_bytes'] = archive.total_read
        keys = checked_keys(files)
        host_index = archive_members(host, host_stamp[0], keys, budget)
        target_conflicts = recipient_conflicts(files, existing, host_index, (row['path'] for row in index_romfs(host)))
        proof['target_path_conflicts'] = target_conflicts
        require(not target_conflicts, 'receptionist_renderer_private_paths_collide_with_existing_resources')
    except (KeyError, ValueError) as error:
        result = dict(proof, status='private_renderer_files_withheld', reason=str(error) if isinstance(error, ValueError)
                      and re.fullmatch(r'[a-z0-9_]{4,110}', str(error)) else type(error).__name__)
        files = {}
    else:
        result = dict(proof, status='private_original_renderer_files_ready', original_bytes_preserved=True,
                      file_count=len(files), byte_count=sum(map(len, files.values())), files=records,
                      categories=dict(Counter(PurePosixPath(path).suffix for path in files)))
    require(source_stamp(IMAGE) == original_stamp and source_stamp(host) == host_stamp,
            'receptionist_renderer_original_inputs_changed')
    return result, files


def self_test():
    assert set(checked_keys(MODELS).values()) == set(MODELS)
    empty = {fnv(path): [] for path in MODELS}
    assert not recipient_conflicts(MODELS, (), empty, ())
    assert recipient_conflicts(MODELS, [MODELS[0].upper()], empty, [MODELS[1]]) == sorted(MODELS[:2])
    named = empty | {fnv(MODELS[2]): ['arc/exact-stock-pack.trpak']}
    assert recipient_conflicts(MODELS, (), named, ()) == [MODELS[2]]
    assert canonical_ref(BASE, 'cc_base.trskl') == 'chara/model_cc_base/model/cc_base.trskl'
    assert renderer_choices('face_alb.bntx', FOLDER) == [f'{FOLDER}/face_alb.bntx']
    assert renderer_choices('../../share/skin_nrm.bntx', FOLDER) == ['chara/share/skin_nrm.bntx']
    try:
        checked_path('chara/con/fixture.trmdl')
    except ValueError:
        pass
    else:
        raise AssertionError('An original Windows device path was accepted')
    print('Exact original actor paths and casefold, loose, and native directory collision checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        report, _ = candidate()
        print(json.dumps(report, allow_nan=False), flush=True)
