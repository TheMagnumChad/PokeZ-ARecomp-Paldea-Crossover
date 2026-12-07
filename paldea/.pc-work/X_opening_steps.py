"""Version 03 opening plans with verified operands and explicit runner blockers."""

from hashlib import sha256
import json
import re

from O_catalogue import read_pinned
from O_closed_anchors import write_private
from W17_msg import read_dat, text
from W4_area_import import resolve
from violet_estate_nemona_message import GREETING_PREFIX_LENGTH, GREETING_PREFIX_SHA
from violet_estate_reminder_message import DISPLAY_SHA
from violet_mother_message_table import EXPECTED, normalized_digest
from za_academy_place_label import geometry


PREFIX = 'message/dat/English/script/'
STEMS = ('common_0030 common_0040 common_0060 common_0065 common_0070 common_0080 common_0088 '
         'common_0090 common_0100 common_0130 common_0135 common_0170 common_0210 common_0220 '
         'common_0225 common_0230 common_0300 stopper school_reception').split()
OLD = '88445f7c7efbeffe37118d350119ca49c2d28fbf0b15d3c3e43894268a8a4eed'
W = 'a7b08b52405193c79a1267766bd7e074642c531c629e62326a416d270827c935'
TAG = re.compile(r'\[VAR [^\]]+\]')


def message_evidence():
    paths = [PREFIX + stem + suffix for stem in STEMS for suffix in ('.tbl', '.dat')]
    sources = resolve(paths, seconds=12, limit=4 << 20)
    banks, matches = {}, {scope: [] for scope in ('first', 'second', 'gate', 'estate_greeting_prefix')}
    targets = {**EXPECTED, 'gate': DISPLAY_SHA, 'estate_greeting_prefix': GREETING_PREFIX_SHA}
    for stem in STEMS:
        tbl_path, dat_path = (PREFIX + stem + suffix for suffix in ('.tbl', '.dat'))
        tbl_owner, tbl, tbl_refusal = sources[tbl_path]
        dat_owner, dat, dat_refusal = sources[dat_path]
        if tbl_refusal or dat_refusal or tbl is None or dat is None:
            raise ValueError(f'Exact bank pair unavailable: {stem}')
        labels, entries = geometry(dat, tbl, 'msg_' + stem + '_max')
        banks[stem] = {'table': tbl_path, 'contents': dat_path, 'table_pack': tbl_owner,
                       'contents_pack': dat_owner, 'table_sha256': sha256(tbl).hexdigest(),
                       'contents_sha256': sha256(dat).hexdigest(), 'dat_count': len(entries),
                       'terminal': labels[-1][0] if len(labels) > len(entries) else None,
                       'labels': [label for label, _ in labels[:len(entries)]]}
        for ordinal, (units, _) in enumerate(read_dat(dat)):
            line = text(units)
            variants = {line, TAG.sub('', line)}
            for scope, fingerprint in targets.items():
                length = GREETING_PREFIX_LENGTH if scope == 'estate_greeting_prefix' else None
                if any(normalized_digest(raw, prefix_length=length) == fingerprint for raw in variants):
                    matches[scope].append([stem, labels[ordinal][0], ordinal])
    wanted = {'first': [['common_0030', 'common_0030_mama_01', 0]],
              'second': [['common_0030', 'common_0030_mama_02', 1]],
              'gate': [['stopper', 'stopper_common_0060_01', 3]],
              'estate_greeting_prefix': [['common_0070', 'common_0070_rival_00', 0]]}
    if matches != wanted:
        raise ValueError(f'Opening display fingerprint join changed: {[len(r) for r in matches.values()]}')
    for stem, expected in {'common_0080': {2: 'common_0080_head_teacher_01a',
                                          6: 'common_0080_head_teacher_01b',
                                          10: 'common_0080_head_teacher_01c'},
                           'common_0088': {18: 'common_0088_rival_03', 19: 'common_0088_rival_04'}}.items():
        if any(banks[stem]['labels'][index] != label for index, label in expected.items()):
            raise ValueError(f'Opening branch label ordinals changed: {stem}')
    return banks, matches


def build():
    previous = read_pinned('chatgpt/N/opening_steps_02.json', OLD)
    joins = read_pinned('chatgpt/W/story_triggers_01.json', W)
    banks, matches = message_evidence()
    actor_claims = {
        'director': ('common_0040', 'npc_event_common_0040_headteacher', 'tr0080_principal'),
        'nemona_private_beach': ('common_0088', 'npc_event_common_0088_rival', 'tr0040_rival'),
    }
    for scenario, actor, template in actor_claims.values():
        for source in joins['scenarios'][scenario]:
            if not any(row['type'] == 'trinity_ObjectTemplate' and row['slots'].get('0') == actor
                       and row['slots'].get('1') == template for row in source['typed_selectors']):
                raise ValueError(f'Typed original actor changed: {actor}')

    areas = {'bedroom_wake': 'p1_home', 'mother': 'p1_home', 'director': 'p1_home',
             'poco_path_lighthouse': 'p1_0501', 'los_platos': 'p1_tt02',
             'mesagoza_arrival': 'p1_mesa', 'academy_entrance': 'p1_acad', 'treasure_hunt': 'p1_acad'}
    extra = {
        'bedroom_wake': ['Named bedroom arrival and camera', 'Get Up choice bank and row'],
        'mother': ['Native scene actor binding and position', 'Native generic talk service'],
        'director': ['Home threshold trigger and destination actor alias', 'Original line selection and item operand'],
        'cabo_poco_estate': ['Field destination and event threshold', 'Cinematic requires separate line dispatch proof'],
        'starter_choice': ['Starter placement activation and per-branch original choice', 'Native gift and nickname entry'],
        'nemona_private_beach': ['Beach destination and actual battle caller', 'Battle payload, control and result handling'],
        'poco_path_lighthouse': ['Native kind-7 arrival selector', 'Original story actor and dialogue'],
        'inlet_grotto_and_legend': ['Original entrance/exit and Miraidon interaction body', 'Ride state value'],
        'los_platos': ['Named host arrival', 'Original town trigger, actor and dialogue'],
        'mesagoza_arrival': ['Named host arrival and story gate', 'Original dialogue and outcome'],
        'academy_entrance': ['Map/area-enter sequencing', 'Original introduction actor and bank row'],
        'treasure_hunt': ['Original final ceremony event/state', 'W7 flag/work persistence and native generic talk'],
    }
    by_stage = {event['stage']: event for event in previous['events']}
    if set(by_stage) != set(extra) or len(previous['events']) != 12:
        raise ValueError('Opening stage inventory changed')

    def talk(scope, actor=None):
        bank, label, ordinal = matches[scope][0]
        return {'talk': [bank, label], 'npc': actor, 'source_dat_ordinal': ordinal,
                'evidence_scope': 'reviewed_display_fingerprint' if scope != 'estate_greeting_prefix'
                else 'reviewed_prefix_only'}

    by_stage['mother']['verified_original'] = {
        'actor': 'a_t01_i01_mama', 'template': 'tr0880_mother',
        'talk_operands': [talk(scope, 'a_t01_i01_mama') for scope in ('first', 'second')],
        'first_pair_compiled_sites': {'main_lua_root_child_9375': [5, 10, 15, 20],
                                      'main_lua_root_child_9500': [6]}}
    by_stage['director']['verified_original'] = {'actor': actor_claims['director'][1],
        'template': actor_claims['director'][2], 'candidate_bank': 'common_0040'}
    by_stage['cabo_poco_estate']['verified_original'] = {
        'stopper_line': talk('gate'), 'estate_earlier_greeting_prefix': talk('estate_greeting_prefix')}
    by_stage['starter_choice']['verified_original'] = {
        'actor_groups': ['common_0060', 'common_0090'], 'delivered_choice_bank': 'common_0080',
        'choice_owner_native_read_ordinals': {'choice': 1395, 'acceptance': 1397, 'nickname': 1359},
        'source_named_starter_lines': {'906': [2, 'common_0080_head_teacher_01a'],
                                       '909': [6, 'common_0080_head_teacher_01b'],
                                       '912': [10, 'common_0080_head_teacher_01c']},
        'known_trainer_and_personal_species': {'Sprigatito': 906, 'Fuecoco': 909, 'Quaxly': 912},
        'compiled_scenario_factory_root_children': [30822, 502],
        'compiled_descriptor_initial_value_only': ['WEVT_COMMON_0080_FIRST_POKEMON', -1]}
    by_stage['nemona_private_beach']['verified_original'] = {'actor': actor_claims['nemona_private_beach'][1],
        'template': actor_claims['nemona_private_beach'][2], 'earlier_greeting_is_separate': True,
        'delivered_invitation_bank': 'common_0088', 'invitation_owner_native_read_ordinal': 1640,
        'source_invitation_lines': [[18, 'common_0088_rival_03'], [19, 'common_0088_rival_04']],
        'trainer_data_candidates': ['rival_01_hono', 'rival_01_kusa', 'rival_01_mizu']}
    by_stage['poco_path_lighthouse']['verified_original'] = {'region': 'field_0', 'tile': '05_01',
        'fly_scene_point': 'ScenePoint_area01_lighthouse_01', 'host_room_point': None,
        'distinct_tested_travel_spot': ['p1_poco', 'p1_poco_crossover_gate']}
    by_stage['los_platos']['verified_original'] = {'town': 'town_t02', 'map_label': 'ymap_mission_place_name_t02'}
    by_stage['mesagoza_arrival']['verified_original'] = {'town': 'town_c01',
        'map_label': 'ymap_mission_place_name_c01', 'south_receipt_scope': 'outdoor Pokémon Center'}
    by_stage['academy_entrance']['verified_original'] = {'violet_room_family': 'a_sch_entrance01',
        'host_primitive': {'warp': ['p1_acad', 'mj_p1_acad_1']}, 'host_receipt': '440fae3c…4175'}
    by_stage['treasure_hunt']['verified_original'] = {'bank_candidate': 'common_0300',
        'authored_final_gate': 'CROSSOVER_TREASURE_HUNT_OPEN', 'original_ceremony_operand': None}
    for stage, entry in by_stage.items():
        entry.update(w7_event={'event': 'opening_' + stage, 'area': areas.get(stage),
                              'trigger': None, 'requires': [], 'steps': []},
                     runnable=False, admission_blockers=extra[stage])
    by_stage['mother']['w7_event']['steps'] = [
        {'talk': row['talk'], 'npc': row['npc']}
        for row in by_stage['mother']['verified_original']['talk_operands']]
    by_stage['cabo_poco_estate']['w7_event']['steps'] = [{'talk': talk('gate')['talk']}]
    by_stage['academy_entrance']['w7_event']['steps'] = [
        {'warp': ['p1_acad', 'mj_p1_acad_1']}]
    if any(row['runnable'] or not row['admission_blockers'] for row in by_stage.values()):
        raise ValueError('Pending plans must never be runnable')
    return {'schema': 'W7 planning evidence; only runnable records may be loaded',
            'previous_plan_sha256': OLD, 'story_triggers_sha256': W, 'message_banks': banks,
            'compiled_flag_reset': {'lua_sha256': 'c1a4f4e2625912cf0b739a642a79ba3357df0557a544b92da22a6cb139de2815',
                                    'root_child': 2342, 'call_word': 30,
                                    'operands': ['FEVT_COMMON_0065_FORCE_WALK', False],
                                    'event_trigger_verified': False},
            'display_joins': matches, 'events': list(by_stage.values()), 'runnable_events': []}


if __name__ == '__main__':
    result = build()
    print(json.dumps({'stages': len(result['events']), 'aligned_banks': len(result['message_banks']),
                      'display_joins': len(result['display_joins']), 'runnable_events': len(result['runnable_events']),
                      'sha256': write_private('X', 'opening_steps_04.json', result)}))
