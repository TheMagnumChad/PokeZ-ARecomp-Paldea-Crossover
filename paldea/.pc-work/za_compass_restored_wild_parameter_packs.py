"""Check four exact flattened Z-A wild parameter pack names without opening their members."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_enrollment_attribution import json_input, require
from violet_scene_stage import source_stamp
from za_native_hotel_saved_pose_compare import released_report
from za_native_trace_packs import INPUT, load_archive_index


RESTORE = 'ca942824cc08c6a8db1e503a467bb3e7a300f829c857ac4e35916c80e5acdaab'
TARGET_JOB = 'paldea-za-compass-restored-form-target-02'
TARGET_SHA = '3fa5e4bb5c243eadc2b57642b7af8da50c5c5b10313f35d97e92379f788e43e6'
STOCK_JOB = 'paldea-unified-za-stock-fletchling-parameter-delivery-02'
STOCK_SHA = 'aa197c5abe408731895873c8bfce4004dcc4ef58929e06ca9888b6be958cddf4'
STOCK_SPAN = (0x562967C0, 0x100)
PREFIX = 'arc/param_chrdatacharacterpokemonwild_single'
PACKS = {role: f'{PREFIX}{species:04d}_{form:02d}_00.bin.trpak' for role, species, form in (
    ('base_spewpa', 665, 0), ('restored_spewpa', 665, 18),
    ('stock_fletchling', 661, 0), ('fletchling_model_number', 753, 0),
)}


def exact_pack_checks(starts, names):
    require(len(starts) == len(names) + 1, 'compass_wild_parameter_index_extents_changed')
    expected = set(PACKS.values())
    matches = {}
    for i, name in enumerate(names):
        if name in expected:
            require(name not in matches and 0 <= starts[i] < starts[i + 1], 'compass_wild_parameter_owner_ambiguous')
            matches[name] = (starts[i], starts[i + 1] - starts[i])
    require(matches.get(PACKS['stock_fletchling']) == STOCK_SPAN and PACKS['fletchling_model_number'] not in matches,
            'compass_wild_parameter_stock_owner_controls_changed')
    return {role: {'exact_pack_name': name, 'indexed_archive_span': matches.get(name)} for role, name in PACKS.items()}


def main():
    started = monotonic()
    target = released_report(TARGET_JOB, TARGET_SHA)
    require(target['kind'] == 'za_compass_restored_form_target'
            and target['source_restore_receipt_sha256'] == RESTORE and target['species_form'] == [665, 18]
            and target['native_exact_personal_form_present'] is True
            and all(target['catalogue_paths'][f'{form}_wild_parameters']['indexed_owners'] == []
                    for form in ('base', 'restored')),
            'compass_wild_parameter_exact_native_target_changed')
    stock = released_report(STOCK_JOB, STOCK_SHA)
    controls = stock['exact_pack_name_checks']
    require(stock['kind'] == 'za_stock_fletchling_parameter_delivery' and stock['rooted_stock_parameter_path'] is False
            and controls['0661']['present_by_exact_pack_name'] is True
            and controls['0753'] == {'present_by_exact_pack_name': False, 'observed_reads': {}}
            and len(controls['0661']['observed_reads']) == 2
            and all(row['whole_request_ordinals'] == [1570] for row in controls['0661']['observed_reads'].values()),
            'compass_wild_parameter_stock_trace_controls_changed')
    inputs = json_input(INPUT / 'input-receipt.json')
    require(all(inputs[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')),
            'compass_wild_parameter_offline_inputs_changed')
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    starts, names, _, _ = load_archive_index(image)
    checks = exact_pack_checks(starts, names)
    require(source_stamp(image) == stamp and monotonic() - started < 0.85, 'compass_wild_parameter_source_or_time_bound')
    print(json.dumps({'kind': 'za_compass_restored_wild_parameter_pack_directory', 'target_receipt_sha256': TARGET_SHA,
                      'stock_delivery_receipt_sha256': STOCK_SHA, 'exact_pack_checks': checks,
                      'pack_payload_bytes_read': 0, 'native_parameter_selection_verified': False},
                     allow_nan=False), flush=True)


def self_test():
    start, width = STOCK_SPAN
    starts = [100, 140, start, start + width, start + width + 24]
    names = [PACKS['base_spewpa'], PACKS['restored_spewpa'].replace('_00.bin', '_01.bin'),
             PACKS['stock_fletchling'], None]
    checks = exact_pack_checks(starts, names)
    assert checks['base_spewpa']['indexed_archive_span'] == (100, 40)
    assert checks['restored_spewpa']['indexed_archive_span'] is None
    assert checks['stock_fletchling']['indexed_archive_span'] == STOCK_SPAN
    for bad, message in ((PACKS['fletchling_model_number'], 'compass_wild_parameter_stock_owner_controls_changed'),
                         (PACKS['base_spewpa'], 'compass_wild_parameter_owner_ambiguous')):
        try:
            exact_pack_checks(starts, [*names[:-1], bad])
        except ValueError as error:
            assert str(error) == message
        else:
            raise AssertionError('An unexpected control or duplicate owner passed')
    print('Synthetic exact flattened pack checks, positive and negative controls, and duplicate refusal passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else main)()
