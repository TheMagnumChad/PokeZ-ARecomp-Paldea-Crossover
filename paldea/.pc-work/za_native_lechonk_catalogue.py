"""Check exact candidate Z-A species asset paths without opening game payloads."""

from collections import Counter
import json
from time import monotonic

from probe_world_resources import _Budget, fnv
from violet_scene_selector import archive_members
from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_trace_packs import INPUT, load_archive_index
from za_native_wild_entry_trace import ARCHIVE, ENTRY, read_history


PERSONAL = 'avalon/data/personal_array.bin'
TARGET = '0915'
STOCK_MOTION = 'arc/ik_pokemondatapm0733pm0733_00_00pm0733_00_00_base.trmdt.trpak'
STOCK_WILD = 'arc/param_chrdatacharacterpokemonwild_single0677_00_00.bin.trpak'
CONTROLS = {STOCK_MOTION: (2001, 3_991_545_328, 1_610_080, 65_954),
            STOCK_WILD: (2000, 4_699_962_256, 272, 65_953)}


def model_folder(digits):
    stem = f'pm{digits}_00_00'
    return f'ik_pokemon/data/pm{digits}/{stem}/{stem}'


def wild_path(digits):
    return f'param_chrdata/character/pokemon/wild_single/{digits}_00_00.bin'


QUERIES = {'personal_table': PERSONAL,
           'target_model': model_folder(TARGET) + '.trmdl',
           'target_base_motion': model_folder(TARGET) + '_base.trmdt',
           'target_wild_parameters': wild_path(TARGET),
           'stock_base_motion_control': model_folder('0733') + '_base.trmdt',
           'stock_wild_parameters_control': wild_path('0677')}


def named_target_counts(names):
    asset = f'arc/ik_pokemondatapm{TARGET}pm{TARGET}_'
    wild = f'arc/param_chrdatacharacterpokemonwild_single{TARGET}_'
    return dict(Counter(name.removesuffix('.trpak').rsplit('.', 1)[-1]
                        for name in names if name and name.endswith('.trpak') and name.startswith((asset, wild))))


def verify_stock_reads(intervals, trace):
    for pack, (ordinal, start, width, ms) in CONTROLS.items():
        if intervals.get(pack) != (start, width) or trace[ordinal - 1] != (ARCHIVE, start, width, ms):
            raise ValueError('The two exact pre-existing wild-route archive controls changed')


def main():
    control, trace = read_history(ENTRY)
    setup = receipt(INPUT / 'input-receipt.json')
    if (control['supplied_save_seed'] != 'lumiose-open-01'
            or not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged'))):
        raise ValueError('Expected the same staged stock Z-A input and reviewed Wild Zone trace')
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    starts, names, _, _ = load_archive_index(image)
    intervals = {name: (starts[i], starts[i + 1] - starts[i]) for i, name in enumerate(names) if name}
    verify_stock_reads(intervals, trace)
    keys = {role: fnv(path) for role, path in QUERIES.items()}
    if len(set(keys.values())) != len(keys):
        raise ValueError('Exact catalogue paths collided')
    budget = _Budget()
    budget.deadline = monotonic() + 10
    catalogue = archive_members(image, stamp[0], keys.values(), budget)
    results = {}
    for role, path in QUERIES.items():
        owners = catalogue[keys[role]]
        owner = owners[0] if len(owners) == 1 and owners[0] in intervals else None
        results[role] = {'queried_path': path, 'directory_rows': len(owners), 'unique_indexed_owner': owner}
    if source_stamp(image) != stamp:
        raise ValueError('The private archive changed during the exact metadata check')
    print(json.dumps({'candidate_origin': 'Violet Lechonk DevNo 915; Z-A mapping unverified',
                      'queried_form_spelling': f'pm{TARGET}_00_00', 'positive_native_trace': ENTRY,
                      'verified_full_stock_control_reads': [{'pack': pack, 'ordinal': evidence[0]}
                                                            for pack, evidence in CONTROLS.items()],
                      'named_candidate_family_counts_by_suffix': named_target_counts(names), 'exact_paths': results,
                      'personal_species_form_rows_checked': False, 'gameplay_registration_verified': False,
                      'pack_payloads_read': 0}, indent=2), flush=True)


if __name__ == '__main__':
    main()
