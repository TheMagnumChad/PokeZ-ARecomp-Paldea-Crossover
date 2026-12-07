"""Inspect only fingerprinted encounter members in one already-observed Violet owner."""

from hashlib import sha256
import json
import re
from time import monotonic

from probe_world_resources import _Budget, _Reader, fnv, vector
from tools.select_trinity_schemas import _fnv
from violet_lechonk_battle_attribution import ARCHIVE, trace_history
from violet_lechonk_model_root import ZA_PERSONAL, ZA_PERSONAL_SHA, exact_report
from violet_lechonk_pokedex_attribution import BATTLE_REPORT, BATTLE_REPORT_SHA
from violet_retained_field_owners import IMAGE, PRIVATE, READ_COUNT, RUN, TRACE_SHA, bounded, fingerprints
from violet_scene_bedroom_mother_actor import direct_strings
from violet_scene_dependencies import Archive, archive_members
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp


OWNER = 'arc/worlddataencountsettingsettingdata.bin.trpak'
SPAN = (2_209_228_864, 2_534_880)
PRIOR = PRIVATE / 'runs/paldea-violet-retained-field-owners-01/child.log'
PRIOR_SHA = 'b6bd90d0c8ef89b89752676f302be37c6d4c07c3abb9a40b9c189b6c69301cbf'
# Exact Violet 4.0.0 excl_files in cached Tera runtime/sv_census.c.
PACKED_SIGNATURES = {34724: 0x888111ef69f71aa3, 36784: 0x8ae3f9b2548a5528, 58984: 0x0a60102c8801df28}
ROW_LIMIT, SLOT_LIMIT = 1024, 30
TARGET = 915
VERSION_SLOT = 28
MODEL_STEM = re.compile(r'pm(?P<species>[0-9]{4})_[0-9]{2}_[0-9]{2}')
MODEL_PATH = re.compile(r'pokemon/data/pm[0-9]{4}/pm[0-9]{4}_[0-9]{2}_[0-9]{2}/[A-Za-z0-9_]+\.(?:trmdl|trmdt|trskl)')


def accepted_source():
    prior = exact_report(PRIOR, PRIOR_SHA)
    personal = exact_report(ZA_PERSONAL, ZA_PERSONAL_SHA)
    battle = exact_report(BATTLE_REPORT, BATTLE_REPORT_SHA)
    stock = fingerprints()
    reads, _ = trace_history(RUN, TRACE_SHA, READ_COUNT)
    named, = prior['scoped_owner_attributions']['known_wild_data_owner']['rows']
    if ((named['owner'], named['indexed_span_bytes'], named['ordinal_first'], named['first_observer_ms'])
            != (OWNER, SPAN[1], 1018, 37918) or named['reads_cover_entire_indexed_interval'] is not True
            or reads[1017] != (ARCHIVE, *SPAN, 37918) or personal['candidate_numeric_key'] != TARGET
            or personal['numeric_personal_lookup']['form_keys'] != [0]
            or battle['exact_candidate_model_owner_already_read_in_both_before_contact'] != {'pm1010_00_00': True}):
        raise ValueError('Expected the earlier whole native encounter owner and positive Z-A numeric target')
    raw, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    if sha256(raw).hexdigest() != stock['bound_sha256']['source_romfs_index']:
        raise ValueError('The source index no longer matches the actual observed field read')


def fingerprinted_members(data, reader, members):
    found = {}
    if not 0 < len(members) <= 4096:
        raise ValueError('The one observed owner exceeds the member-index bound')
    for key, at in members.items():
        table = reader.table(at)
        length = table.scalar(3, 'Q')
        if length not in PACKED_SIGNATURES or table.scalar(1, 'b', -1) < 0:
            continue
        width, offset = vector(table, 4, 1, len(data))
        head = data[offset:offset + min(width, 4096)]
        if not head or _fnv(head) != PACKED_SIGNATURES[length]:
            continue
        if length in found:
            raise ValueError('A title-specific encounter table fingerprint is ambiguous')
        found[length] = key
    return found


def version_control(row):
    entry = row.child(VERSION_SLOT)
    if entry is None:
        return False
    slots = {i for i, present in enumerate(entry.slots) if present}
    if not slots <= {0, 1} or any(entry.scalar(i, 'B') not in (0, 1) for i in slots):
        raise ValueError('Encounter row edition slots do not match the known table shape')
    return slots == {0, 1}


def row_references(row):
    result = {}
    for slot, word in direct_strings(row).items():
        match = MODEL_STEM.fullmatch(word)
        if match:
            result[slot] = (f"pokemon/data/pm{match['species']}/{word}/{word}.trmdl", 'strict_stem_from_row')
        elif MODEL_PATH.fullmatch(word):
            result[slot] = (word, 'strict_full_path_from_row')
    return result


def inspect_rows(payload, budget):
    reader = _Reader(memoryview(payload), budget)
    if [i for i, value in enumerate(reader.root.slots) if value] != [0]:
        raise ValueError('Expected the original one-vector encounter table root')
    rows = [reader.table(at) for at in reader.root.vector(0, ROW_LIMIT, required=True)]
    targets, verified_versions = [], 0
    if not rows or len({row.at for row in rows}) != len(rows):
        raise ValueError('Expected distinct bounded encounter rows')
    for row in rows:
        if len(row.slots) > SLOT_LIMIT:
            raise ValueError('Encounter row exceeds the known title-specific field layout')
        verified_versions += version_control(row)
        if row.scalar(0, 'H') == TARGET:
            targets.append(row_references(row))
    if not verified_versions or len(targets) > 8 or sum(map(len, targets)) > 8:
        raise ValueError('Edition shape failed to corroborate the table or row-reference limit exceeded')
    return len(rows), verified_versions, targets


def main():
    accepted_source()
    stamp = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 15
    results = []
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if archive.packs.get(fnv(OWNER)) != SPAN:
            raise ValueError('The exact fully observed aggregate owner interval changed')
        data, reader, members = archive.read_pack(OWNER, maximum_width=SPAN[1])
        selected = fingerprinted_members(data, reader, members)
        for width, key in sorted(selected.items()):
            member, payload, reason = read_member(archive, OWNER, key, width)
            report = {'member_key': f'{key:016x}', 'decoded_width': width, 'packed_fingerprint_verified': True}
            results.append(report)
            if payload is None or len(payload) != width:
                report.update(status='bounded_decode_withheld', reason=reason)
                continue
            try:
                count, editions, matches = inspect_rows(payload, budget)
            except ValueError:
                budget.check()
                report.update(status='row_layout_unresolved')
                continue
            paths = {path for row in matches for path, _ in row.values()}
            catalog = archive_members(IMAGE, stamp[0], set(map(fnv, paths)), budget) if paths else {}
            report.update(status='verified_encounter_row_shape', decoded_sha256=member['decoded_sha256'],
                          rows_checked=count, edition_shape_controls=editions, target_numeric_rows=len(matches),
                          candidate_resource_slots=[{'row_witness': i, 'slot': slot, 'evidence': evidence,
                                                     'path_key': f'{fnv(path):016x}', 'unique_catalogue_owner': len(catalog[fnv(path)]) == 1}
                                                    for i, row in enumerate(matches) for slot, (path, evidence) in row.items()])
        if archive.total_read != SPAN[1] or len(archive.opened) != 1:
            raise ValueError('The exact one-owner read scope was exceeded')
    if stamp != source_stamp(IMAGE):
        raise ValueError('The original Violet archive changed')
    print(json.dumps({'native_full_owner_read_ordinal': 1018, 'owner_bytes_opened': SPAN[1], 'target_numeric_devid': TARGET,
                      'fingerprint_matches_within_single_owner': len(selected), 'members': results,
                      'encounter_row_form_semantics_verified': False, 'model_registration_or_appearance_verified': False},
                     indent=2), flush=True)


if __name__ == '__main__':
    main()
