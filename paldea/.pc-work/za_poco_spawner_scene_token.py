"""Attribute the exact original createScenePath token without opening asset bodies."""

from argparse import ArgumentParser
import json
import re
from time import monotonic

from probe_world_resources import _Budget, fnv
from violet_lechonk_model_root import exact_report
from violet_scene_dependencies import archive_members
from violet_scene_stage import source_stamp
from za_native_field_members import numbered_parts
from za_native_fletchling_parameter_delivery import CONTROLS_BY_RUN, LOCK, THROW
from za_native_station_third_consent_trace import archive_ranges, history
from za_native_trace_packs import load_archive_index
from za_poco_spawner_scene_source import CREATE_PATH_SHA, FIRST_MODEL_ORDINAL, IMAGE, PRIVATE


SOURCE = PRIVATE / 'runs/paldea-za-poco-spawner-scene-source-03/child.log'
SOURCE_SHA = 'c34600b819ce30ecacda7769d0328f80e478a011c6a14ecfbd0dce51f1d101d3'
TOKEN, STOCK_NAME = 't1_pokemon_object', 'spn_outzone_a0201_450'
PACK_ROLE = re.compile(r'arc/worldik_(?:scene|obj_template)[A-Za-z0-9_./-]{0,228}\.(?:trscn|trsot|trins)\.trpak\Z')
PREFIXES = ('world/ik_scene/parts', 'world/ik_scene/field/area', 'world/ik_scene/field/unity_output')
MATCH_LIMIT = 24


def exact_scope():
    source = exact_report(SOURCE, SOURCE_SHA)
    info = source['exact_create_scene_path_and_activation']
    if (source['kind'] != 'za_poco_stock_spawner_scene_source' or source['original_appearance_and_transform_key_match'] is not True
            or (info['exact_declared_literal'], info['exact_stock_object_name'], info['create_scene_path_sha256'])
            != (TOKEN, STOCK_NAME, CREATE_PATH_SHA) or info['exact_literal_fnv'] != f'{fnv(TOKEN):016x}'
            or info['literal_contains_separator'] is not False or info['exact_loose_original_path_size'] is not None
            or len(info['literal_member_witnesses']) != 1 or info['literal_member_witnesses'][0]['exact_catalogue_owners']
            or info['activation_condition']['count'] != 1):
        raise ValueError('poco_scene_token_prior_exact_literal_or_condition_changed')


def known_catalogue_spellings():
    paths = [path for prefix in PREFIXES for path in numbered_parts(prefix, TOKEN)]
    by_pack = {f"arc/{path.replace('/', '')}.trpak": path for path in paths}
    if len(by_pack) != len(paths):
        raise ValueError('poco_scene_token_canonical_spellings_alias')
    return by_pack


def match_named(starts, names, reads):
    token_named, eligible = 0, []
    for name, start, stop in zip(names, starts[:-1], starts[1:], strict=True):
        if not name or TOKEN not in name:
            continue
        token_named += 1
        if not PACK_ROLE.fullmatch(name):
            continue
        observed = {run: [i for i, lo, hi, _ in rows if (lo, hi) == (start, stop) and i < FIRST_MODEL_ORDINAL]
                    for run, rows in reads.items()}
        eligible.append({'owner': name, 'archive_offset': start, 'owner_bytes': stop - start,
                         'whole_before_fletchling_model': observed})
        if len(eligible) > MATCH_LIMIT:
            raise ValueError('poco_scene_token_bounded_owner_match_limit')
    return token_named, eligible


def probe():
    exact_scope()
    histories = {run: archive_ranges(history(run, CONTROLS_BY_RUN[run], authored_prefix='unified-za-')[1])
                 for run in (LOCK, THROW)}
    before = source_stamp(IMAGE)
    starts, names, size, _ = load_archive_index(IMAGE)
    if not starts or not any(names) or any(not 0 <= lo < hi <= size for rows in histories.values() for _, lo, hi, _ in rows):
        raise ValueError('poco_scene_token_stock_trace_or_index_extent_changed')
    token_named, eligible = match_named(starts, names, histories)
    spellings = known_catalogue_spellings()
    paths = {row['owner']: spellings[row['owner']] for row in eligible if row['owner'] in spellings}
    keys = {fnv(path) for path in paths.values()}
    if len(keys) != len(paths):
        raise ValueError('poco_scene_token_canonical_path_key_collision')
    budget = _Budget()
    budget.deadline = monotonic() + 12
    directory = archive_members(IMAGE, before[0], keys, budget) if keys else {}
    for row in eligible:
        path = paths.get(row['owner'])
        row['exact_canonical_member'] = path if path and directory[fnv(path)] == [row['owner']] else None
    candidates = [row for row in eligible if all(row['whole_before_fletchling_model'].values())]
    if source_stamp(IMAGE) != before:
        raise ValueError('poco_scene_token_original_source_changed')
    return {'kind': 'za_poco_stock_scene_token_directory', 'source_sha256': SOURCE_SHA,
            'create_scene_token': TOKEN, 'all_token_named_owner_count': token_named,
            'eligible_scene_template_or_instance_owner_count': len(eligible),
            'eligible_owner_count_before_model_in_one_history': sum(any(row['whole_before_fletchling_model'].values()) for row in eligible),
            'full_before_model_in_both': candidates,
            'named_owners_without_full_pair': [row for row in eligible if row not in candidates],
            'original_pack_payloads_read': 0, 'native_selector_or_stock_object_binding_verified': False}


def self_test():
    good = f'arc/worldik_sceneparts{TOKEN}_{TOKEN}_0.trscn.trpak'
    partial = f'arc/worldik_sceneparts{TOKEN}_{TOKEN}_1.trscn.trpak'
    other = f'arc/fieldmodel{TOKEN}.trmdl.trpak'
    late = f'arc/worldik_sceneparts{TOKEN}_{TOKEN}_2.trscn.trpak'
    assert known_catalogue_spellings()[good] == f'world/ik_scene/parts/{TOKEN}_/{TOKEN}_0.trscn'
    stock = [(910, 16, 32, 75), (920, 32, 48, 80), (FIRST_MODEL_ORDINAL, 64, 80, 90)]
    follow = [(909, 16, 32, 75), (915, 32, 43, 77), (920, 64, 80, 80)]
    count, choices = match_named((16, 32, 48, 64, 80), (good, partial, other, late), {LOCK: stock, THROW: follow})
    assert count == 4 and len(choices) == 3
    assert [row['owner'] for row in choices if all(row['whole_before_fletchling_model'].values())] == [good]
    print('Exact role, whole matching read, and already-proven path-grammar checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
