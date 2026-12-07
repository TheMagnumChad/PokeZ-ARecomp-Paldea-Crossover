"""Check numeric key 915 in one exact native Z-A personal member."""

from hashlib import sha256
import json
from time import monotonic

from probe_world_resources import _Budget, _Reader, fnv, vector
from violet_scene_dependencies import Archive, archive_members
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_lechonk_catalogue import PERSONAL, STOCK_MOTION, STOCK_WILD
from za_native_station_profile_diff import bounded_bytes
from za_native_trace_packs import INPUT, PRIVATE


CATALOGUE = PRIVATE / 'runs/paldea-unified-za-lechonk-catalogue-01/child.log'
CATALOGUE_SHA = '7b82a40c5255a830af895a2f98aad75803e5fc05dc1054e7f0243b1e60ffe9b6'
STATION = PRIVATE / 'runs/paldea-unified-za-supplied-station-threshold-trace-01/child.log'
STATION_SHA = '135360bd8184674549e123b008526c1cbf96e4368c147a30cc017accd95f8635'
OWNER = 'arc/avalondatatokusei_array.bin.trpak'
TARGET = 915
STOCK_KEYS = {(25, 0), (172, 0), (677, 0), (733, 0)}
EVO_CONTROL = ((172, 0), (25, 0))
MAX_PACK = 4 * 1024**2
MAX_MEMBER = 2 * 1024**2
MAX_ROWS = 4096
EVO_SLOT = 21  # Cached Z-A tools/za/content_mod.py uses this vector of eight-u16 records.


def exact_report(path, expected):
    raw = bounded_bytes(path, 24 * 1024)
    if sha256(raw).hexdigest() != expected:
        raise ValueError('A required retained native resource witness changed')
    return json.loads(raw)


def verify_prerequisites():
    catalogue = exact_report(CATALOGUE, CATALOGUE_SHA)
    station = exact_report(STATION, STATION_SHA)
    control_packs = {row['pack'] for row in catalogue['verified_full_stock_control_reads']}
    runtime_wild = {overlap['pack'] for row in station['new_archive_ranges'] for overlap in row['named_overlaps']
                    if overlap['read_begins_at_pack_start'] and overlap['read_fully_within_pack']}
    early_controls = {f'arc/param_chrdatacharacterpokemonwild_single{number:04d}_00_00.bin.trpak' for number in (25, 172)}
    table = catalogue['exact_paths']['personal_table']
    if (table != {'queried_path': PERSONAL, 'directory_rows': 1, 'unique_indexed_owner': OWNER}
            or control_packs != {STOCK_WILD, STOCK_MOTION} or not early_controls <= runtime_wild):
        raise ValueError('The observed stock identifiers or exact personal owner changed')


def key_index(tables):
    rows = {}
    for row in tables:
        # Test only the packed layout previously verified on Violet. Stock Z-A controls below authenticate it here.
        at = row.field(0, 4)
        if at is not None and any(at < row.at + slot < at + 4 for slot in row.slots if slot):
            raise ValueError('Personal identity candidate overlaps another field')
        packed = row.scalar(0, 'I')
        key = (packed & 0xffff, packed >> 16)
        if key in rows or (key[0] == 0 and key[1] != 0):
            raise ValueError('Personal identity candidate is not a unique key')
        rows[key] = row
    return rows


def corroborated_lookup(tables, species_key=TARGET):
    rows = key_index(tables)
    if not STOCK_KEYS <= rows.keys():
        raise ValueError('The packed key hypothesis missed a stock ID/form control')
    parent, target = EVO_CONTROL
    source = rows[parent]
    count, at = vector(source, EVO_SLOT, 16, 64)
    if not any((source.reader.unpack('H', at + i * 16 + 12), source.reader.unpack('H', at + i * 16 + 14)) == target
               for i in range(count)):
        raise ValueError('The stock Pichu-to-Pikachu evolution did not corroborate the key hypothesis')
    forms = sorted(form for species, form in rows if species == species_key)
    return {'status': 'present' if forms else 'absent', 'base_form_present': 0 in forms, 'form_keys': forms,
            'complete_unique_key_count': len(rows), 'stock_id_form_controls_verified': sorted(STOCK_KEYS),
            'stock_evolution_control_verified': EVO_CONTROL}


def main():
    verify_prerequisites()
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected the current offline private inputs')
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 15
    key = fnv(PERSONAL)
    if archive_members(image, stamp[0], (key,), budget)[key] != [OWNER]:
        raise ValueError('Expected the earlier unique native Z-A personal owner')
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        archive.read_pack(OWNER, maximum_width=MAX_PACK)
        member, payload, reason = read_member(archive, OWNER, key, MAX_MEMBER)
        if member is None:
            raise ValueError('The unique native table directory row has no matching archive member')
        opened, packed_bytes = len(archive.opened), archive.total_read
    if stamp != source_stamp(image) or opened != 1 or not 0 < packed_bytes <= MAX_PACK:
        raise ValueError('Source changed or the probe exceeded its single-owner limit')
    if reason is None:
        try:
            reader = _Reader(memoryview(payload), budget)
            roots = reader.root.vector(0, MAX_ROWS, required=True)
            lookup = corroborated_lookup(reader.table(at) for at in roots)
        except ValueError:
            budget.check()
            lookup = {'status': 'unresolved_schema', 'numeric_presence_withheld': True}
    else:
        lookup = {'status': 'unresolved_member_decode', 'reason': reason, 'numeric_presence_withheld': True}
    print(json.dumps({'logical_path': PERSONAL, 'indexed_owner': OWNER, 'archive_member': member,
                      'candidate_numeric_key': TARGET, 'numeric_personal_lookup': lookup,
                      'reviewed_catalogue_pm0915_paths_matched': 0, 'pack_bytes_inspected': packed_bytes,
                      'localized_species_identity_or_native_model_registration_verified': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
