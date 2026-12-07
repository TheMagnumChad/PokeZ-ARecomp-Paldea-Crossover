"""Compose two already admitted stock Academy actors for one private diagnostic."""

from hashlib import sha256
from struct import unpack

from violet_scene_bedroom_mother_actor import nested_reader
from violet_scene_compose import compose_scene, object_graph
from violet_scene_dependencies import _Budget, _Reader
from violet_scene_station_assets import LAYER
from za_academy_actor_registration import (
    ACTOR, ACTOR_NUMBERED, DRIVER_DRESS_SPAN, DRIVER_NAME, NAME_PEER_FRAME_SHA, NAME_PEER_SHA, PEER_OWNERS,
)
from za_academy_driver_message import HISTORIES, HOLD, PACK_BYTES, START, TALK, history, scoped_read
from za_academy_independent_scene import ACTOR_NAME_PEER_RUN, ACTOR_TWO_RUN
from za_academy_receptionist_actor import srt_fields
from za_academy_receptionist_driver_placement import DRIVER_SHA, exact_pair, placement_lanes, prepare as desk_pose
from za_academy_train_messages import is_academy_driver
from za_native_hotel_npc_activation_slots import LABELS
from za_native_scene_delivery import QA
from za_native_station_profile_diff import WORK, bounded_bytes, load_control
from za_native_station_third_consent_trace import archive_ranges
from za_native_trace_packs import trace_path, trace_rows
from za_paldea_world_qa import sealed_receipt


LIDA_NAME = LABELS[45]
LIDA_SHA = '843d43dc637398b1ce144755ffda0e7c0c32ff8ee5df710502ee8d9ff5035344'
ACTOR_BYTES = 123360
ALIASES = (ACTOR, ACTOR_NUMBERED)
INPUT_SCRIPT = '900:A:10,2530:RSTICK_RIGHT:78,2730:STICK_LEFT:20,2960:STICK_UP:26,3250:A:10'
CAPTURES = (2625, 2780, 3030, 3220, 3390, 3530)
STOP = 3580
DRIVER_CONTROL_SHA = '699be4d552451ae53f090aac31739c5f88dd74a6da72f2b2b45289bf8866b3cc'
COMBINED_SHA = '03907766884293c39b7e6b020e90cf70613f3979daa8e6cf01f31726788cdf9e'


def train_driver_scope(payload):
    budget = _Budget()
    reader = _Reader(memoryview(payload), budget)
    roots = reader.root.vector(4, 2, required=True)
    graph = object_graph(reader, roots)
    names = []
    for root in roots:
        body = nested_reader(reader, graph[root])
        names.append(body.raw_string(body.root.pointer(0, required=True)).decode('ascii'))
    if len(names) != 2 or names.count(DRIVER_NAME) != 1:
        raise ValueError('Expected one designated train Driver in the two-actor lobby')
    scope = {'native_area': 'p1_acad', 'scene': ACTOR_NUMBERED,
             'root_ordinal': names.index(DRIVER_NAME), 'placement_name': DRIVER_NAME}
    if not is_academy_driver(scope):
        raise ValueError('The train Driver left the designated Academy actor slot')
    return scope


def check_control(control):
    driver, digest = load_control(WORK / f'unified-za-{TALK}.json')
    if digest != DRIVER_CONTROL_SHA or control != dict(driver, label=ACTOR_TWO_RUN):
        raise ValueError('Expected the original native taxi replay with only a private label change')


def readback(run, rows, *, desk_owners=PEER_OWNERS, taxi_required=True, scene_sha=COMBINED_SHA, reads=None):
    scene, = [row for row in rows if row['logical_path'] == ACTOR_NUMBERED]
    if scene['mounted_sha256'] != scene_sha or not scene['complete_native_read_range']:
        raise ValueError('The combined Academy actor scene did not load in full')
    first = scene['first_read']['ordinal']
    expected = desk_owners | {DRIVER_DRESS_SPAN: 'driver_dress'}
    if taxi_required:
        expected[(START, PACK_BYTES)] = 'taxi_dialogue'
    post = {}
    def collect(entries):
        for ordinal, start, end, _ in archive_ranges(entries):
            role = expected.get((start, end - start))
            if role and ordinal > first:
                post.setdefault(role, []).append(ordinal)

    if reads is None:
        with trace_path(run / 'romfs-reads.log').open('rb') as stream:
            collect(trace_rows(stream))
    else:
        collect(reads)
    return {'passed': set(expected.values()) == set(post), 'scene_sha256': scene_sha,
            'scene_first_read_ordinal': first, 'post_scene_native_owner_reads': post,
            'exact_runtime_scene_digest_verified': scene['matching_runtime_digest_bytes'] == scene['expected_bytes'],
            'two_visible_actors_and_independent_taxi_interaction_verified': False}


def prepare():
    """Return the two Academy scene aliases and the exact independent native witnesses."""
    control, talk_trace, cuts = history(TALK, HISTORIES[TALK], authored_prefix='unified-za-')
    if (control['input'], tuple(control['capture_frames']), control['stop_frame']) != (INPUT_SCRIPT, CAPTURES, STOP):
        raise ValueError('The exact reviewed taxi interaction script changed')
    _, hold_trace, _ = history(HOLD, HISTORIES[HOLD], authored_prefix='unified-za-')
    taxi_reads = scoped_read(talk_trace, hold_trace, cuts)
    driver = exact_pair(QA / TALK / 'data' / LAYER, ALIASES, ACTOR_BYTES, DRIVER_SHA)
    lida = exact_pair(QA / ACTOR_NAME_PEER_RUN / 'data' / LAYER, ALIASES, ACTOR_BYTES, LIDA_SHA)
    talk_area = sealed_receipt(TALK, HISTORIES[TALK][1])['academy_area_registry']
    lida_area = sealed_receipt(ACTOR_NAME_PEER_RUN, NAME_PEER_SHA)['academy_area_registry']
    for area in (talk_area, lida_area):
        fixture, save = area['stock_actor_fixture'], area['save']
        if (fixture['passed'] is not True or fixture['complete_actor_paths'] != [ACTOR_NUMBERED]
                or fixture['runtime_digest_actor_paths'] != [ACTOR_NUMBERED]
                or save['final_main_matches_input'] is not True or save['same_ordered_party'] is not True):
            raise ValueError('The released Academy actor fixture or signed save witness changed')
    driver_witness = talk_area['stock_actor_fixture']['driver_name_control']
    driver_ordinal = driver_witness['driver_outfit_owner_reads']['complete_exact_ordinal_after_placement']
    lida_witness = lida_area['stock_actor_fixture']['name_only_control']
    lida_ordinals = lida_witness['character_owner_reads']['female']['complete_exact_ordinals_after_placement']
    lida_frame = QA / ACTOR_NAME_PEER_RUN / 'data/build/frames/frame_02625.png'
    if (driver_witness['renamed_sha256'] != DRIVER_SHA or driver_witness['stock_driver_name'] != DRIVER_NAME
            or driver_witness['driver_outfit_whole_after_placement'] is not True
            or not any((ordinal, start, end - start) == (driver_ordinal, *DRIVER_DRESS_SPAN)
                       for ordinal, start, end, _ in archive_ranges(talk_trace))
            or lida_witness['renamed_sha256'] != LIDA_SHA or lida_witness['female_full_post_placement_and_male_absent'] is not True
            or lida_ordinals != {'base_motion': 1356, 'model_and_locator': 1357}
            or sha256(bounded_bytes(lida_frame, 8 << 20)).hexdigest() != NAME_PEER_FRAME_SHA):
        raise ValueError('The prior stock taxi interaction or the stock Lida render witness changed')

    budget = _Budget()
    driver_graph, _, driver_lanes = placement_lanes(driver, DRIVER_NAME, budget)
    lida_graph, locations, original = placement_lanes(lida, LIDA_NAME, budget)
    desk, source = desk_pose()
    desk_graph, desk_locations, desk_lanes = placement_lanes(desk[ACTOR_NUMBERED], DRIVER_NAME, budget)
    if driver_graph != lida_graph or desk_graph != lida_graph or locations != desk_locations or driver_lanes != original:
        raise ValueError('The two stock fixtures or source reception pose use different scene layouts')
    posed = bytearray(lida)
    for at, lane in zip(locations, desk_lanes, strict=True):
        posed[at:at + len(lane)] = lane
    lida_at_desk = bytes(posed)
    if placement_lanes(lida_at_desk, LIDA_NAME, budget) != (lida_graph, locations, desk_lanes):
        raise ValueError('The stock Lida graph did not retain the exact source desk pose')
    for at, lane in zip(locations, original, strict=True):
        posed[at:at + len(lane)] = lane
    if posed != lida or driver_lanes[2] == desk_lanes[2]:
        raise ValueError('The desk pose must preserve stock Lida and remain separate from the taxi position')

    result, composed = compose_scene(driver, lida_at_desk, budget=budget)
    reader = _Reader(memoryview(result), budget)
    roots = reader.root.vector(4, 2, required=True)
    graph = object_graph(reader, roots)
    bodies = [nested_reader(reader, graph[at]) for at in roots]
    actual = [(body.raw_string(body.root.pointer(0, required=True)), srt_fields(body.root, budget)[1]) for body in bodies]
    if (len(graph) != 8 or sha256(result).hexdigest() != COMBINED_SHA
            or actual != [(DRIVER_NAME.encode('ascii'), driver_lanes), (LIDA_NAME.encode('ascii'), desk_lanes)]):
        raise ValueError('The combined Academy scene must retain two separate stock actor roots in order')

    return dict.fromkeys(ALIASES, result), {
        'kind': 'private_academy_two_stock_actor_admission_control',
        'numbered_scene': ACTOR_NUMBERED, 'scene_composition': composed,
        'stock_driver': {
            'placement': DRIVER_NAME, 'receipt_sha256': HISTORIES[TALK][1], 'source_scene_sha256': DRIVER_SHA,
            'position_xyz': unpack('<3f', driver_lanes[2]), 'stock_interaction_input': control['input'],
            'outfit_owner_span': DRIVER_DRESS_SPAN, 'outfit_read_ordinal': driver_ordinal,
            'taxi_owner_span': (START, PACK_BYTES), 'taxi_read_ordinal': taxi_reads[0][0],
            'talk_and_reply_frame_sha256': HISTORIES[TALK][4],
        },
        'stock_lida': {
            'placement': LIDA_NAME, 'receipt_sha256': NAME_PEER_SHA, 'source_scene_sha256': LIDA_SHA,
            'position_xyz': unpack('<3f', desk_lanes[2]), 'source_reception_pose_sha256': source['original_violet_pose_sha256'],
            'reposed_scene_sha256': sha256(lida_at_desk).hexdigest(), 'only_srt_fields_changed': source['srt_fields'],
            'owner_spans': {role: {'span': span, 'read_ordinal': lida_ordinals[role]} for span, role in PEER_OWNERS.items()},
        },
        'stock_tables_and_appearance_resources_unchanged': True,
        'two_visible_actors_and_independent_taxi_interaction_verified': False,
    }
