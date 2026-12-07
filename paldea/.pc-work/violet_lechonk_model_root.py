"""Resolve and inspect only the original Violet Lechonk root model descriptor."""

from hashlib import sha256
from io import BytesIO
import json
import re
from time import monotonic

from probe_world_resources import _Budget, _Reader, fnv
from violet_retained_field_owners import IMAGE, READ_COUNT, RUN, TRACE_CAP, TRACE_SHA, bounded, fingerprints
from violet_scene_dependencies import Archive, archive_members, model_mesh_refs
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_lechonk_personal import exact_report
from za_native_station_asset_identity import member_coverage
from za_native_trace_packs import PACK_ARCHIVE, PRIVATE, load_archive_index, trace_rows


STEM = 'pm0915_00_00'
FOLDER = f'pokemon/data/pm0915/{STEM}'
BASE = f'{FOLDER}/{STEM}.trmdl'
OWNER_PREFIX = f'arc/pokemondatapm0915{STEM}'
PRECEDENT = 'arc/pokemondatapm1007pm1007_11_00pm1007_11_00_base.trmdt.trpak'
OWNER_LEAF = re.compile(rf'{STEM}(?:_00)?\.trmdl')
ZA_CONTROL = PRIVATE / 'runs/paldea-unified-za-hotel-actor-member-01/child.log'
ZA_CONTROL_SHA = '8ad723327b9e14ec766c7d02113d6d0661bf72bcaa0a664381e0910de0a5974e'
ZA_PERSONAL = PRIVATE / 'runs/paldea-unified-za-lechonk-personal-01/child.log'
ZA_PERSONAL_SHA = '6cf810b6732c8143f7e5bf95fb9bbc414f7c389a97c1968170f4001dd794e021'
PACK_CAP, MODEL_CAP, MESH_CAP = 8 * 1024**2, 16 * 1024, 8


def control_layout():
    control = exact_report(ZA_CONTROL, ZA_CONTROL_SHA)
    personal = exact_report(ZA_PERSONAL, ZA_PERSONAL_SHA)
    evidence = control['members']['root_model']
    layout = control['one_model_layout']
    if (evidence['status'] != 'exact_member_with_complete_occupied_request' or not evidence['encoded_coverage']['baseline_reads']
            or layout['status'] != 'bounded_model_layout_verified' or layout['mesh_reference_count'] != 3
            or 1 not in layout['root_present_slots'] or personal['candidate_numeric_key'] != 915
            or personal['numeric_personal_lookup']['form_keys'] != [0]):
        raise ValueError('Expected native full-read Z-A model and numeric personal controls')
    return {'logical_path': evidence['logical_path'], 'root_present_slots': layout['root_present_slots'],
            'mesh_reference_count': layout['mesh_reference_count'], 'decoded_size': layout['decoded_size']}


def retained_reads():
    run = fingerprints()
    raw, _ = bounded(RUN / 'romfs-reads.log', TRACE_CAP)
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    if (sha256(raw).hexdigest() != TRACE_SHA
            or sha256(index).hexdigest() != run['bound_sha256']['source_romfs_index']):
        raise ValueError('The original Violet trace or source index changed')
    rows = list(trace_rows(BytesIO(raw)))
    if len(rows) != READ_COUNT or any(path != PACK_ARCHIVE.encode('ascii') or not width for path, _, width, _ in rows):
        raise ValueError('Expected the exact previous Violet archive-only trace')
    return [(i, at, at + width, ms) for i, (_, at, width, ms) in enumerate(rows, 1)]


def candidate_paths(family):
    leaves = {name.removeprefix(OWNER_PREFIX).removesuffix('.trpak') for name in family}
    paths = {BASE, *(f'{FOLDER}/{leaf}' for leaf in leaves if OWNER_LEAF.fullmatch(leaf))}
    if len(paths) > 2 or len(set(map(fnv, paths))) != len(paths):
        raise ValueError('Expected only bounded exact base-form model candidates')
    return sorted(paths)


def choose_model(paths, owners, family):
    match = [(path, owner[0]) for path in paths if len(owner := owners[fnv(path)]) == 1 and owner[0] in family]
    return next((row for row in match if row[0] == BASE), match[0] if len(match) == 1 else None)


def model_summary(payload, logical, budget, size, indexes, native):
    root = _Reader(memoryview(payload), budget).root
    count, refs = model_mesh_refs(payload, logical)
    if not 0 < count <= MESH_CAP or not refs:
        raise ValueError('The exact root has no bounded typed mesh reference set')
    possible = {path for paths in refs.values() for path in paths}
    owners = archive_members(IMAGE, size, set(map(fnv, possible)), budget)
    links = []
    for literal, paths in sorted(refs.items()):
        select = [(path, owner[0]) for path in paths if len(owner := owners[fnv(path)]) == 1 and owner[0] in indexes]
        links.append({'mesh_literal': literal, 'unique_exact_mesh_owner': dict(zip(('logical_path', 'owner_pack'), select[0]))
                      if len(select) == 1 else None})
    slots = [i for i, off in enumerate(root.slots) if off]
    return {'mesh_vector_slot_1_validated': True, 'root_present_slots': slots, 'mesh_reference_count': count,
            'same_root_slot_set_as_stock_za': slots == native['root_present_slots'], 'mesh_links': links}


def main():
    native = control_layout()
    reads = retained_reads()
    stamp = source_stamp(IMAGE)
    starts, names, width, _ = load_archive_index(IMAGE)
    indexes = {name: (starts[i], starts[i + 1] - starts[i]) for i, name in enumerate(names) if name}
    if PRECEDENT not in indexes or any(stop > width for _, _, stop, _ in reads):
        raise ValueError('Expected the locally witnessed Violet Pokémon path grammar and valid trace limits')
    family = {name for name in indexes if name.startswith(OWNER_PREFIX) and name.endswith('.trpak')}
    queries = candidate_paths(family)
    budget = _Budget()
    budget.deadline = monotonic() + 15
    directory = archive_members(IMAGE, stamp[0], set(map(fnv, queries)), budget)
    selected = choose_model(queries, directory, family)
    report = {'candidate_numeric_species_form': [915, 0], 'named_base_family_owners': len(family),
              'root_queries': [{'logical_path': path, 'directory_rows': len(directory[fnv(path)])} for path in queries],
              'za_native_trmdl_comparator': native, 'pack_payloads_opened': 0,
              'same_species_registration_rig_or_animation_verified': False}
    if selected is None:
        report['status'] = 'no_unique_root_with_exact_same_family_owner'
    else:
        logical, owner = selected
        interval = indexes[owner]
        report.update(logical_path=logical, owner=owner, indexed_owner_bytes=interval[1])
        if not 0 < interval[1] <= PACK_CAP:
            report['status'] = 'exact_named_owner_above_read_bound'
        else:
            with IMAGE.open('rb') as stream:
                archive = Archive(IMAGE, stream, budget)
                if archive.packs.get(fnv(owner)) != interval:
                    raise ValueError('The exact model owner interval changed')
                archive.read_pack(owner, maximum_width=interval[1])
                member, payload, reason = read_member(archive, owner, fnv(logical), MODEL_CAP)
                if member is None or archive.total_read != interval[1] or len(archive.opened) != 1:
                    raise ValueError('Expected the exact in-pack member and one bounded owner open')
                member_reads = member_coverage(archive, owner, logical, reads)
                report.update(archive_member=member, pack_payloads_opened=len(archive.opened),
                              complete_encoded_coverage_in_retained_replay=member_reads)
                if payload is None:
                    report.update(status='exact_member_decode_withheld', reason=reason)
                else:
                    try:
                        report['descriptor'] = model_summary(payload, logical, budget, stamp[0], indexes, native)
                    except ValueError:
                        budget.check()
                        report['status'] = 'exact_member_descriptor_layout_unresolved'
                    else:
                        report['status'] = 'exact_root_descriptor_and_mesh_layout_verified'
    if source_stamp(IMAGE) != stamp:
        raise ValueError('The private Violet source changed during inspection')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
