"""Join the sealed Poco wild-zone scene and tables for one exact private Continue diagnostic."""

from hashlib import sha256

from verify_violet_academy_walk_runtime import scoped_readback
from verify_za_wild_spawn_handoff import BASE, ENTRIES
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_profile_diff import MAX_ROWS, WORK, load_control, profile_identity, read_profile
from za_poco_gare_arrival import ARRIVAL_MAIN_SHA, ARRIVAL_RECEIPT_SHA, admitted_arrival
from za_poco_independent_scene import (AREA, COLLIDER, COLLIDER_BYTES, COLLIDER_SHA, NUMBERED, OUTDOOR_WILD_ZONE_CONTACT_RUN,
                                       OUTDOOR_SPAWNER_GRID_DISPATCH_RUN, OUTDOOR_SPAWNER_GRID_GATE_RUN, OUTDOOR_SPAWNER_GRID_PAIR_RUN,
                                       OUTDOOR_SPAWNER_GRID_RUN, OUTDOOR_SPAWNER_GRID_RUNS, OUTDOOR_SPAWNER_GRID_SUCCESSOR_RUN,
                                       OUTDOOR_SPAWNER_GRID_FRAME_RUN, OUTDOOR_SPAWNER_GRID_SUFFIX_RUN, OUTDOOR_SPAWNER_GRID_PROVIDER_RUN,
                                       OUTDOOR_SPAWNER_GRID_PROVIDER_LOOP_RUN,
                                       OUTDOOR_SPAWNER_LEAF_RUN,
                                       OUTDOOR_WILD_ZONE_REBASE_RUN,
                                       OUTDOOR_WILD_ZONE_REGISTRY_RUN,
                                       OUTDOOR_WILD_ZONE_RUN as RUN, OUTDOOR_WILD_ZONE_RUNS, OUTDOOR_WILD_ZONE_STREAM_RUN, QA)
from za_poco_native_wild_zone_registration import KEY, PLACEMENT, STOCK_GATE_SHA, candidate as registration_candidate
from za_poco_spawner_owner_profile import OWNER, PASS
from za_poco_spawner_row import LOOSE, write_tables
from za_poco_zone_gate_observer import HOLDER_SHA, POCO_NUMBERED_SCENE_SHA


VOLUME_JOB = 'paldea-za-poco-private-wild-volume-scene-preflight-02'
VOLUME_SHA = '28e2687d10e12b2b15ee00a1410bc22cb171926ad3078c14c5a5f9d4ec726abc'
REGISTRATION_JOB = 'paldea-za-poco-native-wild-zone-registration-01'
REGISTRATION_SHA = 'ba26f9af6508daa8888bad47c29513f88f8242954d20079b7b04290d4393c45a'
SCENE_BYTES = 866424
SCENE_SHA = '8cd4e868e33c07de60d9bf486f64fb8ce66d92cd692fcbfbe223d9ef4518f77e'
TABLES = {
    'world/ik_data/field/area/field_wild_zone/field_wild_zone_array.bin': (
        7316, 'a843d0e2c537ecbe6d22ea056248975aec59a80ba29636e84878afcfe069bf56'),
    'world/ik_data/field/zone/wild_zone_data/wild_zone.bin': (
        4360, '0cfc77ed50f82e36c429da3950960b213a7309087a938a7037da83ee70159afa'),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(body):
    return len(body), sha256(body).hexdigest()


def match_candidates(base, deliver_volume, deliver_registration, volume_receipt, registration_receipt):
    require(identity(base) == (421728, POCO_NUMBERED_SCENE_SHA), 'The exact visible empty-holder scene changed before the additive volume')
    volume, composed = deliver_volume()
    registration, table_bytes = deliver_registration()
    require(volume == volume_receipt and registration == registration_receipt
            and volume['private_area_volume_name'] == registration['matching_private_placement_name_required'] == PLACEMENT
            and volume['original_scene_roots_kept'] == 6 and volume['same_original_collision_component'] is True
            and volume['private_root_origin_is_exact_supported_poco_save_pose'] is True
            and registration['private_zone_id'] == KEY and registration['private_area_scene_name'] == AREA
            and registration['original_gate_parameters_sha256'] == STOCK_GATE_SHA
            and registration['both_original_conditions_same_preserved_vector_and_subtree'] is True
            and set(table_bytes) == set(TABLES) and identity(composed) == (SCENE_BYTES, SCENE_SHA)
            and all(identity(body) == TABLES[path] for path, body in table_bytes.items()),
            'The exact measured volume, paired table bytes or untouched native gates changed')
    return composed, table_bytes


def mount_candidate(base):
    from za_poco_stock_wild_instance import private_volume_candidate

    return match_candidates(base, private_volume_candidate, registration_candidate, released_report(VOLUME_JOB, VOLUME_SHA),
                            released_report(REGISTRATION_JOB, REGISTRATION_SHA))


def stage_tables(data, payloads):
    require(data in tuple(QA / label / 'data' for label in OUTDOOR_WILD_ZONE_RUNS)
            and data.resolve(strict=True) == data and set(payloads) == set(TABLES)
            and all(identity(payloads[path]) == pair for path, pair in TABLES.items()),
            'Expected only the two admitted native zone tables on the fresh private retry')
    rows = tuple({'logical_path': path, 'relative_file': (LOOSE / path).as_posix(), 'size': size, 'sha256': digest}
                 for path, (size, digest) in TABLES.items())
    write_tables(data, rows, payloads)
    return rows


def scene_identity_for(label, visible):
    if label in OUTDOOR_SPAWNER_GRID_RUNS:
        from za_poco_spawner_grid_qa import mounted_parent_identity

        return mounted_parent_identity(visible['spawner_leaf'])
    if label == OUTDOOR_SPAWNER_LEAF_RUN:
        from za_poco_spawner_leaf_registry import mounted_parent_identity

        return mounted_parent_identity(visible['spawner_leaf'])
    if label not in (OUTDOOR_WILD_ZONE_REBASE_RUN, OUTDOOR_WILD_ZONE_CONTACT_RUN):
        return SCENE_BYTES, SCENE_SHA
    from za_poco_private_volume_rebase import NAMESPACE_SHA, SLOT, TARGET, relative_reference

    proof = visible['private_volume_rebase']
    new_sha = proof['candidate_scene_sha256']
    require(proof['original_native_fixture_sha256'] == SCENE_SHA and proof['original_namespace_report_sha256'] == NAMESPACE_SHA
            and proof['candidate_scene_bytes'] == SCENE_BYTES and len(new_sha) == 64 and new_sha != SCENE_SHA
            and proof['all_other_scene_bytes_verified'] is True and proof['edited_object_template_slot'] == SLOT
            and proof['governed_stock_template'] == TARGET and proof['relative_template_reference'] == relative_reference(NUMBERED),
            'Expected the exact one-field private template-path correction before native readback')
    if label == OUTDOOR_WILD_ZONE_CONTACT_RUN:
        from za_poco_stock_zone_contact_alignment import CONTACT_SHA, FOOT_RESIDUAL, HEIGHT_TOLERANCE, REBASED_SCENE_SHA

        aligned = visible['private_volume_contact_alignment']
        updated = aligned['aligned_scene_sha256']
        require(new_sha == aligned['rebased_source_scene_sha256'] == REBASED_SCENE_SHA
                and aligned['contact_wire_report_sha256'] == CONTACT_SHA and aligned['aligned_scene_bytes'] == SCENE_BYTES
                and len(updated) == 64 and updated not in (SCENE_SHA, new_sha)
                and aligned['signed_foot_to_independent_violet_floor_difference'] == FOOT_RESIDUAL
                and 0 <= aligned['represented_f32_sheet_to_violet_support_separation'] <= HEIGHT_TOLERANCE
                and aligned['exact_sheet_contact_within_corroborated_local_section_box'] is True
                and aligned['only_exact_scene_object_y_changed'] is True,
                'Expected the exact one-Y-cell original-sheet alignment before native readback')
        return SCENE_BYTES, updated
    return SCENE_BYTES, new_sha


def verify_run(run, native, staged):
    from za_poco_terrain_contact_qa import (FIELD_LINKS_WINDOW, WILD_ZONE_CONTACT_CONTROL, WILD_ZONE_CONTROL, WILD_ZONE_REBASE_CONTROL,
                                           WILD_ZONE_REGISTRY_CONTROL, WILD_ZONE_STREAM_CONTROL)

    require(run in tuple(QA / label for label in OUTDOOR_WILD_ZONE_RUNS) and run.resolve(strict=True) == run,
            'Expected only an exact fresh private wild-zone integration run')
    control, control_sha = load_control(WORK / f'unified-za-{run.name}.json')
    host = admitted_arrival()['profile_identity']
    expected, digest, library = WILD_ZONE_CONTROL, host['host_sha256'], host['library_sha256']
    if run.name == OUTDOOR_WILD_ZONE_REGISTRY_RUN:
        from za_poco_zone_registry_presence import select_host

        expected = WILD_ZONE_REGISTRY_CONTROL
        _, digest = select_host(control, host)
    elif run.name == OUTDOOR_WILD_ZONE_STREAM_RUN:
        from za_poco_zone_registry_live_control import select_host

        expected = WILD_ZONE_STREAM_CONTROL
        _, digest = select_host(control, host)
    elif run.name == OUTDOOR_WILD_ZONE_REBASE_RUN:
        expected = WILD_ZONE_REBASE_CONTROL
    elif run.name == OUTDOOR_WILD_ZONE_CONTACT_RUN:
        expected = WILD_ZONE_CONTACT_CONTROL
    elif run.name == OUTDOOR_SPAWNER_LEAF_RUN:
        from za_poco_spawner_leaf_registry import CONTROL as expected, select_host

        _, digest = select_host(control, host)
    elif run.name == OUTDOOR_SPAWNER_GRID_RUN:
        from za_poco_spawner_grid_qa import CONTROL as expected, select_host

        _, digest = select_host(control, host)
    elif run.name == OUTDOOR_SPAWNER_GRID_DISPATCH_RUN:
        from za_poco_spawner_grid_dispatch import CONTROL as expected, select_host

        _, digest = select_host(control, host)
    elif run.name == OUTDOOR_SPAWNER_GRID_GATE_RUN:
        from za_poco_grid_gate_inline import CONTROL as expected, select_private

        _, digest, _, library = select_private(control, host)
    elif run.name == OUTDOOR_SPAWNER_GRID_PAIR_RUN:
        from za_poco_grid_pair_inline import CONTROL as expected, select_private

        _, digest, _, library = select_private(control, host)
    elif run.name == OUTDOOR_SPAWNER_GRID_SUCCESSOR_RUN:
        from za_poco_grid_successor_inline import CONTROL as expected, select_private

        _, digest, _, library = select_private(control, host)
    elif run.name == OUTDOOR_SPAWNER_GRID_FRAME_RUN:
        from za_poco_grid_frame_cbz_inline import CONTROL as expected, select_private

        _, digest, _, library = select_private(control, host)
    elif run.name == OUTDOOR_SPAWNER_GRID_SUFFIX_RUN:
        from za_poco_grid_suffix_inline import CONTROL as expected, select_private

        _, digest, _, library = select_private(control, host)
    elif run.name == OUTDOOR_SPAWNER_GRID_PROVIDER_RUN:
        from za_poco_grid_provider_scope import CONTROL as expected, select_private

        _, digest, _, library = select_private(control, host)
    elif run.name == OUTDOOR_SPAWNER_GRID_PROVIDER_LOOP_RUN:
        from za_poco_grid_provider_loop_observer import CONTROL as expected, select_private

        _, digest, _, library = select_private(control, host)
    require(control == expected and profile_identity(native, control, control_sha, FIELD_LINKS_WINDOW) ==
            (ARRIVAL_MAIN_SHA, digest, library),
            'The exact native arrival checkpoint, stock host or matched held inputs changed')
    scene = native['poco_terrain_scene']
    rows = {row['logical_path']: row for row in scene['files']}
    reload = native['poco_terrain_reload']
    render = reload['visible_surface_delivery']
    holder = render['named_empty_holder']
    delivered_scene = scene_identity_for(run.name, staged.visible_renderer)
    require(scene['area'] == AREA and all((rows[path]['expected_bytes'], rows[path]['mounted_sha256']) == expected
                and rows[path]['complete_native_read_range'] is True for path, expected in (
                    (NUMBERED, delivered_scene), (COLLIDER, (COLLIDER_BYTES, COLLIDER_SHA))))
            and reload['native_arrival_receipt_sha256'] == ARRIVAL_RECEIPT_SHA
            and reload['fresh_resume_main_sha256'] == ARRIVAL_MAIN_SHA and all(reload[key] is True for key in (
                'passed', 'same_ordered_complete_party_records', 'byte_identical_independent_main_verified',
                'saved_pose_matches_and_remains_within_violet_support', 'no_jump_point_override'))
            and render['renderer_complete_native_reads'] == 14
            and (holder['active_complete_holder_reads'] or run.name in OUTDOOR_SPAWNER_GRID_RUNS)
            and holder['original_spawner_create_scene_path_preserved'] is True,
            'Expected the private volume, untouched visible ground, exact holder and signed save readback')
    tables = staged.wild_zone_tables
    require(tables is not None and len(tables) == len(TABLES)
            and {row['logical_path']: (row['size'], row['sha256']) for row in tables} == TABLES
            and all(row['relative_file'] == (LOOSE / row['logical_path']).as_posix() for row in tables),
            'The two exact zone table mounts changed')
    delivered = scoped_readback(run, tables)
    profile = read_profile(run, FIELD_LINKS_WINDOW)
    require(0 < len(profile) < MAX_ROWS and BASE + ENTRIES['pass'] == PASS,
            'Expected the exact complete original post-load profile')
    counts = {'scheduler': profile.get(OWNER, 0)} | {name: profile.get(BASE + offset, 0) for name, offset in ENTRIES.items()}
    result = {'passed': delivered['all_focused_full_native_ranges'] is True,
            'private_zone_id': KEY, 'matching_private_volume_name': PLACEMENT, 'private_scene': AREA,
            'baseline_holder_receipt_sha256': HOLDER_SHA, 'volume_structure_receipt_sha256': VOLUME_SHA,
            'paired_registration_receipt_sha256': REGISTRATION_SHA, 'unchanged_stock_gate_parameters_sha256': STOCK_GATE_SHA,
            'paired_table_runtime_delivery': delivered, 'complete_numbered_private_volume_scene_read': rows[NUMBERED],
            'original_violet_ground_read': rows[COLLIDER], 'unchanged_native_arrival_checkpoint_verified': True,
            'observed_profile_frame_window': list(FIELD_LINKS_WINDOW), 'original_native_entry_counts': counts,
            'encounter_pipeline_entry_observed': any(counts.values()),
            'zone_occupancy_gate_values_or_original_violet_population_verified': False}
    if run.name in (OUTDOOR_WILD_ZONE_REBASE_RUN, OUTDOOR_WILD_ZONE_CONTACT_RUN):
        from za_poco_private_volume_rebase import trace_attribution

        result['private_volume_template_path_repair'] = staged.visible_renderer['private_volume_rebase']
        try:
            result['later_stock_volume_template_attribution'] = trace_attribution(run, delivered_scene[0])
        except (OSError, ValueError, KeyError) as error:
            result['later_stock_volume_template_attribution'] = {'status': 'optional_exact_template_attribution_unavailable',
                                                                 'reason': str(error)}
    if run.name == OUTDOOR_WILD_ZONE_CONTACT_RUN:
        result['private_stock_volume_sheet_alignment'] = staged.visible_renderer['private_volume_contact_alignment']
    return result
