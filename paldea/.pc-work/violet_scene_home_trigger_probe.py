"""Inspect the verified shared House trigger template as a scene-schema control."""

import json
from pathlib import Path
import re
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_academy_event_probe import inspect_event, role
from violet_scene_dependencies import Archive, DATA, _Budget, archive_members, fnv
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from violet_scene_station_assets import receipt


PATH = 'world/scene/parts/field/room/a_com_house_a01/a_com_house_a01_camera_/a_com_house_a01_camera_0.trscn'
OWNER = 'arc/worldscenepartsfieldrooma_com_house_a01_a_com_house_a01_0.trscn.trpak'
KEY = 0xc961598e911a6592
SIZE = 5036
DIGEST = '3baf0fdd5a49d02b83747a63f5b19371bb541b9b6fb41e0e67660c2265359341'
SCENE_IDENTITY = {'pack': OWNER, 'member_hash': f'{KEY:016x}', 'encoded_bytes': 1236,
                  'decoded_size_declared': SIZE, 'encoding': 'oodle', 'decoded_sha256': DIGEST}
TEMPLATE_LABEL = re.compile(r'[A-Za-z0-9_./-]{1,180}')
TRIGGER_NAME = re.compile(r'camera|door|entrance|exit|warp|trigger|map_?change|room_?change', re.I)
SCRIPT_PATH = re.compile(r'script/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:hx|lua|luac|blua)')


def verified_shape(prior):
    found = [row for row in prior['children'] if row.get('selected_path') == PATH]
    if not prior['source_unchanged'] or prior['room_catalogue_token'] != 'a_t04_i01' or len(found) != 1 or fnv(PATH) != KEY:
        raise ValueError('house_trigger_prior_source_changed')
    row = found[0]
    scene = row['scene']
    if (row['status'] != 'exact_child_scene_envelope_validated' or row['selected_owner_pack'] != OWNER
            or row['catalogue_label_role'] != 'camera' or any(scene[key] != value for key, value in SCENE_IDENTITY.items())
            or scene['root_objects'] != 4 or scene['reachable_nodes'] != 18
            or scene['reachable_type_counts'].get('trinity_ScriptComponent') != 4
            or scene['reachable_type_counts'].get('trinity_CollisionEventTriggerComponent') != 3):
        raise ValueError('house_trigger_prior_exact_member_changed')
    return scene['reachable_type_counts']


def classify_trigger(text):
    category = role(text)
    if category:
        return category
    if TEMPLATE_LABEL.fullmatch(text) and TRIGGER_NAME.search(text):
        return 'trigger_or_camera_name'
    return None


def main():
    expected_types = verified_shape(receipt(DATA / 'violet-room-child-closure-a-t04-i01-02.json'))
    current = receipt(DATA / 'input-receipt.json')
    if current['violet_version'] != '4.0.0' or not current['both_inputs_ready'] or not current['source_files_unchanged']:
        raise ValueError('house_trigger_current_source_changed')
    image = DATA / 'violet/extracted/v400/romfs/romfs.bin'
    before = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 12
    if archive_members(image, before[0], {KEY}, budget)[KEY] != [OWNER]:
        raise ValueError('house_trigger_exact_catalogue_owner_changed')
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        member, data, reason = read_member(archive, OWNER, KEY, SIZE)
    if reason or member != SCENE_IDENTITY or len(data) != SIZE:
        raise ValueError('house_trigger_exact_member_changed')
    graph = inspect_event(data, budget, classify=classify_trigger)
    if graph['component_counts'] != expected_types:
        raise ValueError('house_trigger_exact_graph_changed')
    paths = {row['literal'] for row in graph['component_pointer_witnesses']
             if row['witness_kind'] == 'script_reference' and SCRIPT_PATH.fullmatch(row['literal'])}
    owners = archive_members(image, before[0], {fnv(path) for path in paths}, budget) if paths else {}
    if source_stamp(image) != before:
        raise ValueError('house_trigger_source_changed_during_probe')
    report = {'scope': 'shared_house_trigger_fixture', 'logical_path': PATH, 'member': member, 'scene': graph,
              'direct_script_catalogue_owners': {path: owners[fnv(path)] for path in sorted(paths)},
              'decoded_members': 1, 'source_unchanged': True, 'bedroom_or_story_event_verified': False}
    with (DATA / 'violet-shared-house-trigger-witness-01.json').open('x', encoding='utf-8') as out:
        json.dump(report, out, indent=2)
        out.write('\n')
    print(json.dumps({'decoded_members': 1, 'matching_pointer_count': graph['matching_pointer_count'],
                      'catalogued_direct_script_paths': sum(len(found) == 1 for found in owners.values()),
                      'bedroom_or_story_event_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, KeyError, ValueError, TypeError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'violet_house_trigger_probe_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
