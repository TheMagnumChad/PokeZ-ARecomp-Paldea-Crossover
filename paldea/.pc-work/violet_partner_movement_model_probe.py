"""Check one exact original partner-movement descriptor for a direct actor model link."""

from hashlib import sha256
import json
import re
from time import monotonic

from probe_world_resources import _Budget, _Reader, fnv
from violet_mother_motion_slot import nonoverlapping, table_blocks
from violet_opening_yard_owners import IMAGE, PRIVATE, bounded
from violet_scene_bedroom_mother_actor import direct_strings
from violet_scene_dependencies import Archive, archive_members
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from violet_summary_range_join import ARCHIVE, read_case
from za_native_hotel_pose import pointer_view, storage_widths
from za_native_station_asset_identity import member_coverage


YARD = PRIVATE / 'runs/paldea-violet-opening-yard-owners-01/child.log'
YARD_SHA = '476aac0ac37e55a717abe8279168405308713f07cb2c8b0fcaca449e8bb83330'
PREFIX = 'world/data/pokemon/partner/partner_movement_data'
EXPECTED = {'0906': (7_717_159_104, 203_232), '0909': (1_668_936_000, 203_248), '0912': (3_459_240_496, 203_216)}
SPRIG = '0906'
ORDINAL, READ_MS = 1334, 109_976
PACKS = {digits: f"arc/{PREFIX.replace('/', '')}{digits}_00_00.bin.trpak" for digits in EXPECTED}
MAX_DESCRIPTOR = 512 * 1024
MAX_TABLES, MAX_LINKS = 12, 6
MODEL_STEM = re.compile(r'pm(?P<id>[0-9]{4})_[0-9]{2}_[0-9]{2}')
MODEL_RESOURCE = re.compile(r'pokemon/data/pm(?P<id>[0-9]{4})/pm(?P=id)_[0-9]{2}_[0-9]{2}/[A-Za-z0-9_]+\.(?:trmdl|trskl|trmsh|trmdt|traef)')


def source_evidence():
    raw, _ = bounded(YARD, 32 * 1024)
    data = json.loads(raw)
    if sha256(raw).hexdigest() != YARD_SHA or data['pack_payloads_opened'] != 0:
        raise ValueError('The exact original starter yard comparison changed')
    found = {row['contained_owner']: row for row in data['exact_repeated_ranges']}
    for digits, pack in PACKS.items():
        row = found[pack]
        if tuple(row['exact_read_range']) != EXPECTED[digits] or row['whole_named_owner_in_both_replays'] is not True:
            raise ValueError('The matched starting-yard movement owner extent changed')
    _, receipt, trace, _ = read_case('sprigatito')
    start, width = EXPECTED[SPRIG]
    if trace[ORDINAL - 1] != (ARCHIVE, start, width, READ_MS):
        raise ValueError('The original named Sprigatito summary read changed')
    return receipt, [(ORDINAL, start, start + width, READ_MS)]


def candidate_paths(digits):
    return tuple(f'{PREFIX}{cut}{digits}_00_00.bin' for cut in ('/', ''))


def model_link(text):
    if MODEL_RESOURCE.fullmatch(text):
        return text, 'strict_rooted_resource_path'
    if stem := MODEL_STEM.fullmatch(text):
        return f"pokemon/data/pm{stem['id']}/{text}/{text}.trmdl", 'strict_rooted_model_stem'
    return None


def descriptor_shape(payload, budget):
    root = _Reader(memoryview(payload), budget).root
    if len(root.slots) > 32:
        raise ValueError('Expected a bounded top-level movement descriptor')
    refs, targets = [], [((), root)]
    protected = [('root_offset', 0, 4), *table_blocks(root)]
    for slot, width in storage_widths(root).items():
        kind, child = pointer_view(root, slot, width)
        if kind == 'table' and nonoverlapping([*protected, *table_blocks(child)]):
            targets.append(((slot,), child))
        if len(targets) > MAX_TABLES:
            raise ValueError('The one-hop movement record limit was exceeded')
    for prefix, table in targets:
        for slot, text in direct_strings(table).items():
            if link := model_link(text):
                refs.append({'field_slot_path': (*prefix, slot), 'logical_path': link[0], 'evidence': link[1]})
    if len(refs) > MAX_LINKS:
        raise ValueError('The bounded rooted model-link count was exceeded')
    return {'root_present_slots': list(storage_widths(root)), 'child_tables_read': len(targets) - 1}, refs


def main():
    receipt, reads = source_evidence()
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    if sha256(index).hexdigest() != receipt['bound_sha256']['source_romfs_index']:
        raise ValueError('The original runtime source index changed')
    stamp = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 14
    candidates = {digits: candidate_paths(digits) for digits in EXPECTED}
    chosen = {path: fnv(path) for paths in candidates.values() for path in paths}
    if len(set(chosen.values())) != 6:
        raise ValueError('The bounded partner path candidates collide')
    lookup = archive_members(IMAGE, stamp[0], chosen.values(), budget)
    matches = {digits: [i for i, path in enumerate(paths) if lookup[chosen[path]] == [PACKS[digits]]]
               for digits, paths in candidates.items()}
    target = matches[SPRIG]
    report = {'repeated_movement_numeric_id': 906, 'whole_named_summary_read_ordinal': ORDINAL,
              'canonical_owner_match_counts': {digits: len(rows) for digits, rows in matches.items()},
              'pack_payloads_opened': 0, 'descriptors_decoded': 0, 'direct_verified_model_links': [],
              'runtime_movement_to_model_binding_verified': False}
    if len(target) == 1 and any(m == target for digits, m in matches.items() if digits != SPRIG):
        path = candidates[SPRIG][target[0]]
        owner = PACKS[SPRIG]
        start, width = EXPECTED[SPRIG]
        with IMAGE.open('rb') as stream:
            archive = Archive(IMAGE, stream, budget)
            if archive.packs.get(fnv(owner)) != (start, width):
                raise ValueError('The exact retained movement owner extent changed')
            archive.read_pack(owner, maximum_width=width)
            member, payload, reason = read_member(archive, owner, chosen[path], MAX_DESCRIPTOR)
            coverage = member_coverage(archive, owner, path, reads)
            if (member is None or not coverage or archive.total_read != width or set(archive.opened) != {owner}
                    or coverage['encoded_size'] != member['encoded_bytes']):
                raise ValueError('The exact movement member readback or single-owner extent changed')
        report.update(pack_payloads_opened=1, member_key=member['member_hash'],
                      complete_original_encoded_coverage=coverage, decoded_width=member['decoded_size_declared'])
        if payload is not None:
            report.update(descriptors_decoded=1, decoded_sha256=member['decoded_sha256'])
            try:
                shape, refs = descriptor_shape(payload, budget)
            except ValueError:
                budget.check()
                report['status'] = 'movement_descriptor_layout_unresolved'
            else:
                keys = {fnv(row['logical_path']) for row in refs}
                owners = archive_members(IMAGE, stamp[0], keys, budget) if keys else {}
                verified = [row for row in refs if len(owners[fnv(row['logical_path'])]) == 1]
                report.update(status='rooted_path_check_completed', descriptor_shape=shape,
                              rooted_candidate_count=len(refs), direct_verified_model_links=verified)
        else:
            report.update(status='bounded_exact_member_decode_withheld', reason=reason)
    else:
        report['status'] = 'no_unique_canonical_movement_witness_with_sibling_grammar_control'
    if source_stamp(IMAGE) != stamp:
        raise ValueError('The original Violet source changed during the read-only check')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
