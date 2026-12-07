"""Stage only the two remapped first-LOD footwear members in private QA storage."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from time import monotonic

from story_avatar_binding_probe import SV_MESH, ZA_MESH
from story_avatar_first_lod_remap import EXPECTED, remap_first_footwear_lod
from story_avatar_model_probe import SV_FOOT, ZA_FOOT
from story_avatar_skin_probe import audit, ordered_skeleton
from violet_scene_dependencies import _Budget, fnv
from violet_scene_stage import asset_path
from za_native_field_members import receipt
from za_native_scene_delivery import ingredient
from za_native_trace_packs import INPUT


NAME = 'violet-ftw0004-lod0-remap-01'
KIND = 'violet_footwear_lod0_remap'
PROOFS = ('story-avatar-model-proof-01.json', 'story-avatar-binding-proof-01.json',
          'story-avatar-skin-proof-01.json', 'story-avatar-skin-lane-proof-01.json')


def model_closure(models, role, pack, first_path, observed):
    row = models[role]
    mesh = PurePosixPath(first_path)
    expected = {
        'first_mesh': first_path, 'lod1_mesh': str(mesh.with_name(mesh.stem + '_lod1.trmsh')),
        'lod2_mesh': str(mesh.with_name(mesh.stem + '_lod2.trmsh')), 'material': str(mesh.with_suffix('.trmtr')),
    }
    model = str(mesh.with_suffix('.trmdl'))
    root = row['archive_member']
    if (row['mesh_reference_count'] != 3 or row['logical_path'] != model or root['pack'] != pack
            or root['member_hash'] != f'{fnv(model):016x}' or observed['mesh']['logical_path'] != first_path):
        raise ValueError('Exact footwear model and first mesh changed')
    references = {edge['logical_path']: edge for edge in row['exact_reference_owners']}
    if len(row['exact_reference_owners']) != len(expected) or set(references) != set(expected.values()):
        raise ValueError('Expected exact first, lower, and material footwear links')
    for label, path in expected.items():
        edge = references[path]
        evidence = 'length_prefixed_descriptor_string' if label == 'material' else 'mesh_vector'
        if (edge['owner_pack'] != pack or edge['member_hash'] != f'{fnv(path):016x}'
                or edge['literal'] != PurePosixPath(path).name or edge['evidence'] != evidence):
            raise ValueError('Footwear model owned reference changed')
    buffer = observed['buffer']
    buffer_path = str(mesh.with_suffix('.trmbf'))
    if (buffer['logical_path'] != buffer_path or buffer['archive_member']['member_hash'] != f'{fnv(buffer_path):016x}'):
        raise ValueError('Exact first footwear model buffer changed')
    return {'model': {'logical_path': model, 'archive_member': root},
            **{label: references[path] for label, path in expected.items()},
            'first_buffer': buffer}


def write_members(directory, payloads, originals, change):
    files = []
    for role, data in payloads.items():
        row = originals[role]
        logical = asset_path(row['logical_path'])
        size, original_sha = EXPECTED['violet'][role]
        output_sha = change['output_sha256'][role]
        if (len(data) != size or row['archive_member']['decoded_sha256'] != original_sha
                or sha256(data).hexdigest() != output_sha or output_sha == original_sha):
            raise ValueError('Unexpected original or remapped footwear member digest')
        relative = Path('payload') / logical
        target = directory / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(data)
        if target.resolve(strict=True) != target or target.stat().st_size != size or target.read_bytes() != data:
            raise ValueError('Private footwear staging readback differs')
        files.append({'role': role, 'logical_path': logical, 'relative_file': relative.as_posix(),
                      'source_entry': row['archive_member'], 'size': size, 'sha256': output_sha,
                      'complete_readback': True})
    return files


def stage():
    root = ingredient(NAME)
    if root.exists():
        raise ValueError('Private footwear stage already exists')
    inputs = receipt(INPUT / 'input-receipt.json')
    if not all(inputs.get(key) is True for key in ('both_inputs_ready', 'source_files_unchanged', 'offline')):
        raise ValueError('Expected current offline inputs')
    models, binding, skin, lanes = (receipt(INPUT / file) for file in PROOFS)
    if models.get('source_unchanged') is not True or models['decoded_descriptors'] != 3:
        raise ValueError('Expected original exact footwear model proof')
    closure = {title: model_closure(models['models'], model[0], model[1], path, lanes['titles'][title])
               for title, model, path in (('za', ZA_FOOT, ZA_MESH), ('violet', SV_FOOT, SV_MESH))}
    donor = binding['titles']['violet']
    donor_names = ordered_skeleton(donor['skeleton'], EXPECTED['violet']['skeleton_order'][0])

    def transform(mesh, buffer, _literal, _names, _budget):
        return {'outputs': remap_first_footwear_lod(mesh, buffer, binding=binding, skin=skin, lanes=lanes)}

    budget = _Budget()
    budget.deadline = monotonic() + 15
    archive = INPUT / 'violet/extracted/v400/romfs/romfs.bin'
    audited = audit(archive, 'violet', donor_names, donor, budget, measure=transform)
    mesh, buffer, change = audited.pop('outputs')
    if audited != {role: lanes['titles']['violet'][role] for role in ('mesh', 'buffer')}:
        raise ValueError('Exact Violet source mesh and buffer provenance changed')

    root.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root.parent, prefix=f'.{NAME}-') as scratch:
        temporary = Path(scratch)
        if temporary.parent != root.parent or temporary.resolve(strict=True) != temporary:
            raise ValueError('Expected direct private footwear stage directory')
        files = write_members(temporary, {'mesh': mesh, 'buffer': buffer}, audited, change)
        manifest = {'kind': KIND, 'source_receipts': PROOFS, 'sources_unchanged': True,
                    'files': files, 'aggregate_bytes': sum(row['size'] for row in files),
                    'first_lod_joint_id_remap': change, 'known_footwear_model_links': closure,
                    'fit_test': {'native_model_and_lower_lods_available': True,
                                 'embedded_first_buffer_literal': PurePosixPath(audited['buffer']['logical_path']).name,
                                 'material_compatibility_verified': False,
                                 'texture_closure_verified': False,
                                 'bind_pose_retargeted': False, 'native_mount_prepared': False,
                                 'live_fit_verified': False}}
        with (temporary / 'receipt.json').open('x', encoding='utf-8') as stream:
            json.dump(manifest, stream, indent=2)
            stream.write('\n')
        temporary.rename(root)
    print(json.dumps({'ingredient': NAME, 'file_count': len(files), 'aggregate_bytes': manifest['aggregate_bytes'],
                      'first_lod_joint_bytes_remapped': change['edited_vertex_joint_bytes']}), flush=True)


if __name__ == '__main__':
    ArgumentParser(description=__doc__).parse_args()
    stage()
