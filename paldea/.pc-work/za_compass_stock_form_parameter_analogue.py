"""Find stock nonzero-form encounter keys without an exact flattened parameter pack hash."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_za_wild_spawn_tables import Archive, IMAGE, OWNER, SPAN, _Budget, _Reader, fnv, number, records, source_stamp
from violet_scene_enrollment_attribution import require
from za_compass_encounter_field_portability import DATA_SHA, PATH, SCHEMA_SHA, STOCK_COUNTS
from za_compass_restored_native_encounter import PARAMETER_JOB, PARAMETER_SHA
from za_compass_restored_wild_parameter_packs import PACKS, PREFIX
from za_native_hotel_saved_pose_compare import released_report
from za_native_lechonk_personal import MAX_ROWS, OWNER as PERSONAL_OWNER, PERSONAL, STOCK_KEYS, key_index, read_member
from za_native_snorunt_evolution_rule import MEMBER_SIZE, PACK_SIZE, PERSONAL_REPORT_SHA


FORM_JOB = 'paldea-za-compass-encounter-form-selectors-01'
FORM_SHA = 'c61d1f03fe7687d44153941b328cea13b79043d25dea05642d867be75d35c2ed'
PERSONAL_JOB = 'paldea-unified-za-lechonk-personal-01'
COHORTS = {661: 18, 664: 12, 666: 14}


def pack_name(species, form):
    return f'{PREFIX}{species:04d}_{form:02d}_00.bin.trpak'


def encounter_forms(fields, rows):
    species, form, low, high = (fields[name] for name in ('devNo', 'formNo', 'minLevel', 'maxLevel'))
    counts, explicit = Counter(), Counter()
    for row in rows:
        dev = number(row, species, 7, 'i')
        if dev not in COHORTS:
            continue
        counts[dev] += 1
        key = (dev, number(row, form, 7, 'i'))
        if 1 <= number(row, low, 7, 'i') <= number(row, high, 7, 'i') <= 100 and (
                key == (661, 0) or 1 <= key[1] <= 255 and row.field(form['id'], 4) is not None):
            explicit[key] += 1
    require(counts == COHORTS and explicit[661, 0] == 18 and not (explicit[664, 18] or explicit[666, 18]),
            'compass_stock_form_analogue_known_encounter_controls_changed')
    return explicit


def compare_keys(encounters, personal, packs):
    outcomes = []
    for key, rows in sorted(encounters.items()):
        species, form = key
        if not form:
            continue
        outcomes.append({'species_form': key, 'original_valid_level_rows_with_explicit_form': rows,
                         'native_personal_exact_key_present': key in personal,
                         'base_flattened_pack_spelling_hash_indexed': fnv(pack_name(species, 0)) in packs,
                         'exact_form_flattened_pack_spelling_hash_indexed': fnv(pack_name(species, form)) in packs})
    return outcomes


def main():
    budget = _Budget()
    budget.deadline = monotonic() + 0.85
    forms = released_report(FORM_JOB, FORM_SHA)
    directory = released_report(PARAMETER_JOB, PARAMETER_SHA)
    personal = released_report(PERSONAL_JOB, PERSONAL_REPORT_SHA)
    require(forms['kind'] == 'za_compass_native_encounter_form_selector_audit'
            and (forms['encounter_data_sha256'], forms['encounter_reflection_sha256']) == (DATA_SHA, SCHEMA_SHA)
            and forms['cohort_rows'] == {'661_0': 18, '664_18': 0, '666_18': 0, '664_other': 12, '666_other': 14}
            and directory['native_parameter_selection_verified'] is False
            and personal['logical_path'] == PERSONAL and personal['indexed_owner'] == PERSONAL_OWNER
            and personal['pack_bytes_inspected'] == PACK_SIZE,
            'compass_stock_form_analogue_released_authority_changed')
    stamp = source_stamp(IMAGE)
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        checks = directory['exact_pack_checks']
        require(archive.packs.get(fnv(OWNER)) == SPAN
                and all((list(span) if (span := archive.packs.get(fnv(name))) else None) == checks[role]['indexed_archive_span']
                        and checks[role]['exact_pack_name'] == name for role, name in PACKS.items()),
                'compass_stock_form_analogue_exact_owner_or_pack_controls_changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        _, fields, rows = records(archive, PATH, DATA_SHA, SCHEMA_SHA, budget)
        require(len(rows) == STOCK_COUNTS[1], 'compass_stock_form_analogue_encounter_count_changed')
        forms = encounter_forms(fields, rows)
        archive.read_pack(PERSONAL_OWNER, maximum_width=PACK_SIZE)
        member, data, refusal = read_member(archive, PERSONAL_OWNER, fnv(PERSONAL), MEMBER_SIZE)
        require(refusal is None and member == personal['archive_member'] and len(data) == MEMBER_SIZE
                and set(archive.opened) == {OWNER, PERSONAL_OWNER} and archive.total_read == SPAN[1] + PACK_SIZE,
                'compass_stock_form_analogue_exact_personal_member_or_owner_scope_changed')
        reader = _Reader(memoryview(data), budget)
        indexed = key_index(reader.table(at) for at in reader.root.vector(0, MAX_ROWS, required=True))
        require(len(indexed) == personal['numeric_personal_lookup']['complete_unique_key_count'] == 1445
                and STOCK_KEYS <= indexed.keys() and (665, 18) in indexed and source_stamp(IMAGE) == stamp,
                'compass_stock_form_analogue_personal_controls_or_source_changed')
        outcomes = compare_keys(forms, indexed, archive.packs)
    analogues = [row['species_form'] for row in outcomes if row['native_personal_exact_key_present']
                 and row['base_flattened_pack_spelling_hash_indexed']
                 and not row['exact_form_flattened_pack_spelling_hash_indexed']]
    budget.check()
    print(json.dumps({'kind': 'za_compass_stock_form_parameter_analogue', 'stock_form_receipt_sha256': FORM_SHA,
                      'parameter_directory_receipt_sha256': PARAMETER_SHA, 'personal_receipt_sha256': PERSONAL_REPORT_SHA,
                      'same_species_base_present_and_exact_form_spelling_absent': analogues,
                      'stock_form_candidates': outcomes, 'pack_name_positive_uses_index_hash_only': True,
                      'stock_live_actor_form_or_parameter_lookup_verified': False,
                      'payload_output_bytes': 0}, allow_nan=False), flush=True)


def self_test():
    forms = {(661, 0): 18, (664, 4): 2, (664, 5): 1, (666, 3): 1}
    personal = {(661, 0), (664, 4), (664, 5)}
    packs = {fnv(pack_name(664, 0)): (100, 16), fnv(pack_name(664, 5)): (140, 16)}
    sparse, exact, missing_personal = compare_keys(forms, personal, packs)
    assert sparse == {'species_form': (664, 4), 'original_valid_level_rows_with_explicit_form': 2,
                      'native_personal_exact_key_present': True, 'base_flattened_pack_spelling_hash_indexed': True,
                      'exact_form_flattened_pack_spelling_hash_indexed': False}
    assert exact['exact_form_flattened_pack_spelling_hash_indexed'] and not missing_personal['native_personal_exact_key_present']
    print('Synthetic exact form, base-only path, and missing personal-key controls passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else main)()
