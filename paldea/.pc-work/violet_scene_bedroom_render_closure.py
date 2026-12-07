"""Complete only the prior bedroom render references that hit owner read bounds."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import PurePosixPath
import re
from time import monotonic

from violet_scene_academy_render_closure import exact_encoded_sha
from violet_scene_bedroom_main_closure import CHILD_SHA, COLLISION, DATA, IMAGE, MODEL, OWNER, RUN, bounded, source_stamp
from violet_scene_bedroom_material_recheck import prior_material, recheck_material, recheck_proves_no_extra_references
from violet_scene_dependencies import Archive, MAX_BYTES, MiB, _Budget, archive_members, fnv
from violet_scene_stage import asset_path
from violet_scene_station_assets import receipt


ADMISSION_SHA = 'd9dc0cb962f1c45225acb34a591a8f1fe3a7777e01259419e27f21c64dbf290e'
COLLISION_SHA = 'a351e6e73be1686c8e37a14e175566b782a8dbc6bcff231e4861a345a57d61a8'
FOLLOWUP = DATA / 'violet-native-bedroom-render-closure-02.json'
BOUND_COUNTS = {'texture_owner_archive_byte_bound': 10, 'texture_owner_metadata_scope_bound': 26}
PACK_MEMORY_CAP = 40 * MiB
PACK_VOLUME_CAP = 128 * MiB
DECODED_RENDERER_CAP = 256 * MiB
BUFFER_DECODE_CAP = 44_652_888
HEX = re.compile(r'[0-9a-f]{64}')


def accepted_admission():
    raw, _ = bounded(DATA / 'violet-native-bedroom-main-admission-01.json', 1024 * 1024)
    if sha256(raw).hexdigest() != ADMISSION_SHA:
        raise ValueError('bedroom_render_accepted_admission_digest_changed')
    return json.loads(raw)


def accepted_rows(admission):
    core = admission['core_members']
    collision, = [row for row in core if row['logical_path'] == COLLISION]
    if (admission['source_unchanged'] is not True or admission['accepted_children_sha256'] != CHILD_SHA
            or admission['main_owner']['owner'] != OWNER or admission['main_owner']['indexed_span'] != 4_996_032
            or len(core) != 4 or (collision['decoded_size_declared'], collision['decoded_sha256']) != (23248, COLLISION_SHA)
            or len(admission['unproven_dependencies']) != 36):
        raise ValueError('bedroom_render_exact_main_admission_shape_changed')
    texture = admission['materials_and_textures']
    rows = texture['texture_members']
    unresolved = Counter(row['status'] for row in rows if row['status'] != 'exact_texture_encoded_metadata')
    missing = {(row['material_member'], row['literal'], row['status']) for row in rows
               if row['status'] != 'exact_texture_encoded_metadata'}
    prior_dependencies = {(row.get('parent'), row.get('literal'), row.get('reason')) for row in admission['unproven_dependencies']}
    if (unresolved != BOUND_COUNTS or len(missing) != 36 or prior_dependencies != missing or texture['queries_beyond_bound']
            or texture['unbound_literal_texture_references'] or len(rows) != 432
            or len(rows) != texture['texture_reference_count'] or any(not row['typed_roles'] for row in rows)):
        raise ValueError('bedroom_render_prior_missing_references_not_exact_owner_bounds')
    prior_material(admission)
    return rows


def verify_source_index():
    state = receipt(DATA / 'input-receipt.json')
    native = receipt(RUN / 'receipt.json')
    raw, _ = bounded(IMAGE.parent / 'index.json', 64 * MiB)
    if (state['violet_version'] != '4.0.0' or not state['both_inputs_ready'] or not state['source_files_unchanged']
            or sha256(raw).hexdigest() != native['bound_sha256']['source_romfs_index']):
        raise ValueError('bedroom_render_source_index_changed')


def inventory(admission, texture_rows):
    rows = [row for row in admission['core_members'] if row['logical_path'] != COLLISION]
    by_suffix = Counter(PurePosixPath(row['logical_path']).suffix for row in rows)
    if by_suffix != {'.trmdl': 1, '.trmsh': 1, '.trmtr': 1} or MODEL not in {row['logical_path'] for row in rows}:
        raise ValueError('bedroom_render_exact_descriptor_roles_changed')
    core = {row['logical_path']: row for row in [*rows, *admission['encoded_mesh_buffers']]}
    if not any(path.endswith('.trmbf') for path in core):
        raise ValueError('bedroom_render_encoded_mesh_buffer_missing')
    for row in texture_rows:
        path = row['logical_path']
        member = dict(row['member'], logical_path=path)
        if core.setdefault(path, member) != member:
            raise ValueError('bedroom_render_texture_path_has_inconsistent_metadata')
    for path, row in core.items():
        cap = BUFFER_DECODE_CAP if path.endswith('.trmbf') else MAX_BYTES
        key = 'encoded_sha256' if path.endswith(('.trmbf', '.bntx')) else 'decoded_sha256'
        if (asset_path(path) != path or row['member_hash'] != f'{fnv(path):016x}'
                or row['encoding'] not in ('stored', 'oodle') or not 0 < row['decoded_size_declared'] <= cap
                or not HEX.fullmatch(row.get(key, ''))):
            raise ValueError('bedroom_render_exact_member_or_decoded_size_bound')
    return core


def inventory_hash_collisions(files):
    paths_by_hash = defaultdict(list)
    for path in files:
        paths_by_hash[fnv(path)].append(path)
    return [{'member_hash': f'{key:016x}', 'logical_paths': sorted(paths)}
            for key, paths in sorted(paths_by_hash.items()) if len(paths) > 1]


def close_textures(admission, archive, size, budget, already_read=0):
    prior = accepted_rows(admission)
    pending = sorted({(row['source_pack'], row['logical_path'], row['indexed_owner_span'])
                      for row in prior if row['status'] in BOUND_COUNTS})
    wanted = {path: owner for owner, path, _ in pending}
    if len(wanted) != len(pending) or len(set(map(fnv, wanted))) != len(wanted):
        raise ValueError('bedroom_render_pending_owner_or_hash_collision')
    directory = archive_members(IMAGE, size, {fnv(path) for path in wanted}, budget)
    widths = {}
    for owner, path, width in pending:
        if (directory[fnv(path)] != [owner] or archive.packs.get(fnv(owner), (None, None))[1] != width
                or widths.setdefault(owner, width) != width):
            raise ValueError('bedroom_render_pending_catalogue_owner_or_span_changed')
    if not widths or max(widths.values()) > PACK_MEMORY_CAP or already_read + sum(widths.values()) > PACK_VOLUME_CAP:
        return None, {'withheld_reason': 'bedroom_render_exact_pending_pack_volume_bound', 'pending_exact_owner_spans': widths}
    verified = {}
    for owner in sorted(widths):
        budget.check()
        archive.read_pack(owner, maximum_width=PACK_MEMORY_CAP)
        for candidate_owner, path, _ in pending:
            if candidate_owner != owner:
                continue
            key = fnv(path)
            entry, _ = archive.member(owner, key, decode=False)
            if not entry or entry['pack'] != owner or entry['member_hash'] != f'{key:016x}' or entry['encoding'] not in ('oodle', 'stored'):
                raise ValueError('bedroom_render_exact_pending_texture_member_absent')
            verified[path] = dict(entry, encoded_sha256=exact_encoded_sha(archive, owner, path, entry))
        # The aggregate source volume was checked above. Retain only one admitted pack at a time.
        archive.opened.clear()
        archive.total_read = 0
    textures = [dict(row, status='exact_texture_encoded_metadata', member=verified[row['logical_path']])
                if row['status'] in BOUND_COUNTS else row for row in prior]
    return textures, {'resolved_previously_withheld_texture_references': sum(row['status'] in BOUND_COUNTS for row in prior),
                      'new_exact_texture_members': len(verified), 'pending_exact_owner_spans': widths}


def main():
    admission = accepted_admission()
    verify_source_index()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 33
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        recheck = recheck_material(admission, archive, before[0], budget, PACK_MEMORY_CAP)
        material_complete = recheck_proves_no_extra_references(admission, recheck)
        already_read = archive.total_read
        archive.opened.clear()
        archive.total_read = 0
        rows, result = close_textures(admission, archive, before[0], budget, already_read=already_read)
        result.update(material_binding_recheck=recheck, material_binding_recheck_complete=material_complete)
        if rows is not None:
            files = inventory(admission, rows)
            total = sum(row['decoded_size_declared'] for row in files.values())
            collisions = inventory_hash_collisions(files)
            result.update(renderer_file_count=len(files), decoded_renderer_bytes=total,
                          decoded_renderer_cap_bytes=DECODED_RENDERER_CAP, renderer_fnv_collision_count=len(collisions),
                          renderer_fnv_collision_sample=collisions[:8])
            spans = {row['pack']: archive.packs[fnv(row['pack'])][1] for row in files.values()}
            if collisions:
                result['withheld_reason'] = 'bedroom_render_inventory_fnv_collision'
            elif total > DECODED_RENDERER_CAP:
                result['withheld_reason'] = 'bedroom_render_decoded_inventory_exceeds_cap'
            elif max(spans.values()) > PACK_MEMORY_CAP or sum(spans.values()) > PACK_VOLUME_CAP:
                result.update(withheld_reason='bedroom_render_complete_inventory_pack_volume_bound', complete_exact_owner_spans=spans)
            else:
                result.update(main_render_closure_complete=material_complete, completed_texture_members=rows,
                              exact_renderer_members=list(files.values()), complete_exact_owner_spans=spans)
                if not material_complete:
                    result['withheld_reason'] = 'bedroom_render_refused_material_bindings_remain_unproven'
    if source_stamp(IMAGE) != before:
        raise ValueError('bedroom_render_source_changed_during_read')
    result.update(prior_admission_sha256=ADMISSION_SHA, source_unchanged=True, staged_payloads=0)
    result.setdefault('main_render_closure_complete', False)
    with FOLLOWUP.open('x', encoding='utf-8') as out:
        json.dump(result, out, separators=(',', ':'))
        out.write('\n')
    print(json.dumps({'closure_complete': result['main_render_closure_complete'],
                      'resolved_previously_withheld_texture_references': result.get('resolved_previously_withheld_texture_references', 0),
                      'material_recheck_classifications': result['material_binding_recheck']['classifications'],
                      'renderer_file_count': result.get('renderer_file_count'),
                      'decoded_renderer_bytes': result.get('decoded_renderer_bytes'),
                      'decoded_renderer_cap_bytes': DECODED_RENDERER_CAP,
                      'renderer_fnv_collision_count': result.get('renderer_fnv_collision_count'),
                      'withheld_reason': result.get('withheld_reason'), 'staged_payloads': 0}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'violet_bedroom_render_closure_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
