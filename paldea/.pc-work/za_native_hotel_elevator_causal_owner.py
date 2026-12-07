"""Read two scoped control roles only after a single live marker identifies the elevator owner."""

from argparse import ArgumentParser
from collections import Counter
import json

from violet_scene_bedroom_mother_actor import catalogue_path, nested_reader
from violet_scene_compose import object_graph
from violet_scene_dependencies import _Reader
from za_native_hotel_2f_display_point import PATH as CHILD_PATH, Y_DELTA, run_label
from za_native_hotel_door_points import PATH as LOBBY_CHILD
from za_native_hotel_elevator_2f_scene import (
    CHILD_REPORT_SHA, CONTAINERS, EXACT_CHILD_SHA, FIELD_OBJECT, LOBBY_TOKEN, PROPERTY_SHEET, SCENE_POINT, SELECT,
    SELECT_CONTROL_SHA, SELECT_SHA,
    admission, inspect_child, sealed_owner_evidence, validated_text,
)
from za_native_hotel_saved_pose_compare import checked_pose_run, released_report
from za_native_station_profile_diff import HEX_SHA


REVIEW_EFFECT = 'raised_glyph_no_prompt_no_dialogue_at_same_pose'
CHECK_FRAMES = (4510, 5030)
WIDTH = 8376
MAP_CHANGE_SHEET_ROLE = 'event_category_map_change'
LOCAL_POINTS = {'ExitPoint', 'InteractDisplayPoint'}


def require_marker_evidence(stage, proof, label, owner):
    expected = {'status': 'private_display_marker_staged', 'original_sha256': EXACT_CHILD_SHA,
                'child_role_report_sha256': CHILD_REPORT_SHA, 'logical_path': CHILD_PATH, 'size': WIDTH,
                'typed_display_points': 5, 'compatible_inline_vec3_points': 5, 'unsupported_pose_count': 0,
                'marked_owner_indices': [owner], 'y_delta': Y_DELTA, 'elevator_binding_verified': False}
    mounted = proof['mounted_readback']
    (file,) = mounted['files']
    if (any(stage.get(key) != value for key, value in expected.items())
            or not HEX_SHA.fullmatch(stage['sha256']) or proof['stage_sha256'] != stage['sha256']
            or (mounted['run'], mounted['all_focused_full_native_ranges'], file['logical_path'], file['mounted_sha256'],
                file['expected_bytes'], file['native_contiguous_read_bytes'], file['complete_native_read_range']) !=
                (label, True, CHILD_PATH, stage['sha256'], WIDTH, WIDTH, True)
            or proof['visual_review_required'] is not True or proof['elevator_binding_verified'] is not False):
        raise ValueError('The independently released singleton marker and full exact mounted read changed')


def bind_causal_review(args):
    point = args.door_index
    label = run_label((point,))
    prefix = 'paldea-unified-za-hotel-2f-points-' + str(point)
    stage = released_report(prefix + '-stage-01', args.stage_report_sha256)
    proof = released_report(prefix + '-verify-01', args.readback_report_sha256)
    require_marker_evidence(stage, proof, label, point)
    stock, _ = checked_pose_run(SELECT, SELECT_CONTROL_SHA, SELECT_SHA,
                                tuple(zip(CHECK_FRAMES, (args.stock_prompt_sha256, args.stock_dialogue_sha256))))
    marked, _ = checked_pose_run(label, args.marked_control_sha256, args.marked_receipt_sha256,
                                 tuple(zip(CHECK_FRAMES, (args.marked_prompt_sha256, args.marked_dialogue_sha256))), layer=label)
    expected = stock | {'label': label, 'scene_identity_ingredient': label, 'stop_frame': 5180,
                        'capture_frames': list(CHECK_FRAMES), 'input': stock['input'].removesuffix(',5290:A:10,5960:A:10')}
    if (marked != expected or not marked['input'].endswith(',4680:A:10')
            or args.reviewed_effect != REVIEW_EFFECT):
        raise ValueError('The reviewed single-point contrast or shared first interaction input changed')


def exact_fields(root, role_slot, role, child_path, local_points):
    if validated_text(root, role_slot) != role:
        return None
    result = []
    for slot, stored in enumerate(root.slots):
        if not stored or slot == role_slot:
            continue
        text = validated_text(root, slot)
        if text == LOBBY_TOKEN:
            result.append({'slot': slot, 'kind': 'exact_stock_1f_area_literal'})
        elif text and catalogue_path(child_path, text) == LOBBY_CHILD:
            result.append({'slot': slot, 'kind': 'exact_verified_1f_child_resource_literal'})
        elif text in local_points:
            result.append({'slot': slot, 'kind': 'same_owner_typed_scene_point_literal', 'point_kind': text})
    return result


def project_active_owner(data, budget, prior, point):
    door, = (row for row in prior['direct_typed_component_classes']
             if len(row['node_path']) == 2 and row['node_path'][0] == point)
    points = [row for row in prior['direct_named_scene_points'] if len(row['node_path']) == 2 and row['node_path'][0] == point]
    names = Counter(row['scene_point_name'] for row in points)
    display = [row for row in points if tuple(row['node_path']) == (point, 3) and row['scene_point_name'] == 'InteractDisplayPoint']
    if (len(display) != 1 or prior['child_logical_path'] != CHILD_PATH
            or (door['typed_component'], door['class_witness']) != (FIELD_OBJECT.decode('ascii'), 'MapChangeDoor')):
        raise ValueError('The reviewed point is not rooted beside one sealed stock MapChangeDoor control')
    local_points = {name for name in LOCAL_POINTS if names[name] == 1}
    reader = _Reader(memoryview(data), budget)
    roots = reader.root.vector(4, 8, required=True)
    graph = object_graph(reader, roots)
    owner = graph[roots[point]]
    children = owner[5]
    control = door['node_path'][1]
    if owner[1] not in CONTAINERS or graph[children[control]][1] != FIELD_OBJECT or graph[children[3]][1] != SCENE_POINT:
        raise ValueError('The active point, owner and exact direct field-object component no longer agree')
    sheet_indices = [idx for idx, at in enumerate(children) if graph[at][1] == PROPERTY_SHEET]
    scopes = [(control, door['class_slot'], 'MapChangeDoor')]
    if len(sheet_indices) == 1:
        scopes.append((sheet_indices[0], 0, MAP_CHANGE_SHEET_ROLE))
    reports = []
    for idx, role_slot, role in scopes:
        node = graph[children[idx]]
        body = nested_reader(reader, node) if 0 < node[3] <= 768 else None
        fields = exact_fields(body.root, role_slot, role, CHILD_PATH, local_points) if body is not None else None
        reports.append({'node_path': [point, idx], 'declared_role': role, 'supported_control_role': fields is not None,
                        'exact_literal_witnesses': fields or []})
    return {'causally_selected_owner_index': point, 'display_point_path': [point, 3],
            'direct_property_sheet_sibling_count': len(sheet_indices), 'bounded_control_reads': reports,
            'destination_field_semantics_verified': False, 'runtime_region_request_verified': False}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--door-index', type=int, choices=range(5), required=True)
    parser.add_argument('--reviewed-effect', choices=(REVIEW_EFFECT,), required=True)
    for name in ('stage-report', 'readback-report', 'marked-control', 'marked-receipt', 'stock-prompt', 'stock-dialogue',
                 'marked-prompt', 'marked-dialogue'):
        parser.add_argument(f'--{name}-sha256', required=True)
    args = parser.parse_args()
    if any(not HEX_SHA.fullmatch(value) for name, value in vars(args).items() if name.endswith('_sha256')):
        raise ValueError('Expected all actual single-point stage, native readback and reviewed frame seals')
    bind_causal_review(args)
    prior = sealed_owner_evidence()
    admission()
    result = inspect_child(owner_evidence=prior, observe_exact_child=lambda data, budget, proof:
                           project_active_owner(data, budget, proof, args.door_index))
    print(json.dumps({'child_role_report_sha256': CHILD_REPORT_SHA, 'child_decoded_sha256': EXACT_CHILD_SHA,
                      'selection_receipt_sha256': SELECT_SHA, 'marked_receipt_sha256': args.marked_receipt_sha256,
                      'single_point_stage_report_sha256': args.stage_report_sha256,
                      'single_point_readback_report_sha256': args.readback_report_sha256,
                      'matched_prompt_and_first_dialogue_frames_checked': True, 'control_projection': result}), flush=True)


if __name__ == '__main__':
    main()
