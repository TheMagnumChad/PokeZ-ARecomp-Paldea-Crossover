"""Find stock help statements about filling the Mega Power gauge."""

from argparse import ArgumentParser
import json
import re
from types import FunctionType

import za_native_mega_plus_help as help_source
from za_native_mega_request_caller_slice import pinned, require
from za_native_mega_request_caller_slice_recovery import WORK
from za_native_hotel_saved_pose_compare import released_report


HELP_SOURCE = '3d431603fef08621f85bb992301b3da5c46f63b0947a7427157735f440c1a4d7'
HELP_NAMES_JOB = 'paldea-za-native-plus-help-control-names-01'
HELP_NAMES_SHA = 'ed43144bea1375d3a8593e13ef9d6de15eb4e257475009b47510c7b98076fe85'
POWER = re.compile(r'\b(?:mega\s+(?:power|energy|gauge)|(?:power|energy)\s+gauge)\b', re.I)
CONTEXT = re.compile(POWER.pattern + r'|\bmega evol(?:ve|ves|ved|ution)\b|\bpower orbs?\b', re.I)
FILL = re.compile(r'\b(?:fill(?:s|ed|ing)?|re(?:fill|charge)(?:s|d|ed|ing)?|charg(?:e|es|ed|ing)|'
                  r'replenish(?:es|ed|ing)?|build(?:s|ing)?\s+up|restor(?:e|es|ed|ing))\b', re.I)
GAUGE = re.compile(POWER.pattern + r'|\bgauge\b', re.I)
LINK = re.compile(r'\b(?:by|when(?:ever)?|once|as|after|each time|while)\b', re.I)
NEGATIVE = re.compile(r"\b(?:not|never|without|unless|cannot|can[’']t|do(?:es)?n[’']t)\b", re.I)
TRIGGERS = {
    'use_moves_or_attacks': re.compile(r'\b(?:us(?:e|es|ed|ing)|perform(?:s|ed|ing)?)\b.{0,38}\b(?:mov(?:e|es)|attacks?)\b', re.I),
    'hit_or_land_attack': re.compile(r'\b(?:land(?:s|ed|ing)?\b.{0,36}\b(?:hits?|attacks?|moves?)|'
                                     r'hit(?:s|ting)?\b.{0,30}\b(?:a |an |the |opposing |wild )?(?:pok[ée]mon|opponents?|targets?))\b', re.I),
    'deal_damage': re.compile(r'\b(?:deal(?:s|t|ing)?|inflict(?:s|ed|ing)?)\s+(?:\w+\s+){0,2}damage\b', re.I),
    'take_damage': re.compile(r'\b(?:tak(?:e|es|ing)|receiv(?:e|es|ed|ing)|sustain(?:s|ed|ing)?)\s+(?:\w+\s+){0,2}damage\b', re.I),
    'defeat_opponent': re.compile(r'\b(?:defeat(?:s|ed|ing)?|knock(?:s|ed|ing)?\s+out)\b.{0,38}\b(?:pok[ée]mon|opponents?|targets?)\b', re.I),
    'collect_pickups': re.compile(r'\b(?:pick(?:s|ed|ing)?\s+up|collect(?:s|ed|ing)?|gather(?:s|ed|ing)?|touch(?:es|ed|ing)?)\b.{0,50}'
                                  r'\b(?:orbs?|spheres?|drops?|power|energy|shards?|particles?|objects?|items?)\b', re.I),
    'participate_in_battle': re.compile(r'\b(?:battling|battle|battles|fight|fighting)\b', re.I),
}
PICKUPS = {name: re.compile(pattern, re.I) for name, pattern in {
    'orb': r'\borbs?\b', 'sphere': r'\bspheres?\b', 'drop': r'\bdrops?\b', 'shard': r'\bshards?\b',
    'particle': r'\bparticles?\b', 'ball': r'\bballs?\b',
}.items()}


def witnesses(text, **_):
    result = []
    for clause in re.split(r'(?<=[.!?])\s+|[;\r\n]+', text):
        normalized = ' '.join(''.join(char if char.isprintable() else ' ' for char in clause).split())
        fill = FILL.search(normalized)
        if len(normalized) > 384 or not fill or not GAUGE.search(normalized):
            continue
        found = {role: match for role, pattern in TRIGGERS.items() if (match := pattern.search(normalized))}
        linked = []
        if not NEGATIVE.search(normalized):
            for role, cause in found.items():
                if (fill.end() < cause.start() and LINK.search(normalized, fill.end(), cause.start())
                        or cause.end() <= fill.start() and (LINK.search(normalized, 0, cause.start())
                                                            or normalized[:cause.start()].strip() == '')):
                    linked.append(role)
        result.append({'fill_statement_trigger_roles': sorted(found), 'explicit_directional_phrase_roles': sorted(linked),
                       'pickup_object_classes': sorted(name for name, marker in PICKUPS.items() if marker.search(normalized)),
                       'direct_mega_power_or_gauge_reference': bool(POWER.search(normalized))})
    return result


def admit():
    pinned(WORK / 'za_native_mega_plus_help.py', 128 << 10, HELP_SOURCE)
    control = released_report(HELP_NAMES_JOB, HELP_NAMES_SHA)
    require(control['kind'] == 'za_english_plus_move_help_tokens'
            and control['prior_tag_arguments_sha256'] == help_source.TAG_ARGUMENTS_SHA
            and control['catalogue_sha256'] == help_source.CATALOGUE_SHA and control['raw_messages_emitted'] is False,
            'The exact released control-name help lineage changed')


def readback():
    admit()
    # Reuse the exact archive and record bounds. Select charge contexts instead of the controller-verb contexts.
    scope = vars(help_source) | {'INPUT_VERB': re.compile(r'\S'), 'CONTROL_CONTEXTS': {'gauge': CONTEXT},
                                 'input_markers': witnesses}
    result = FunctionType(help_source.readback.__code__, scope)(tokens=True)
    for bank in result['banks']:
        if 'input_markers' in bank:
            bank['gauge_help_markers'] = bank.pop('input_markers')
    return {'kind': 'za_stock_english_mega_gauge_fill_help', 'control_help_receipt_sha256': HELP_NAMES_SHA,
            'catalogue_sha256': result['catalogue_sha256'], 'banks': result['banks'],
            'pack_payloads_read': result['pack_payloads_read'], 'raw_messages_emitted': False,
            'native_charge_source_or_pickup_route_verified': False}


def self_test():
    fill, = witnesses('Fill the Mega Power gauge by using moves in battle.')
    assert fill['explicit_directional_phrase_roles'] == ['participate_in_battle', 'use_moves_or_attacks']
    pickup, = witnesses('When you collect glowing orbs, the Mega Power gauge fills.')
    assert pickup['explicit_directional_phrase_roles'] == ['collect_pickups'] and pickup['pickup_object_classes'] == ['orb']
    negation, = witnesses('The Mega Power gauge does not fill by using moves.')
    assert negation['explicit_directional_phrase_roles'] == []
    shared, = witnesses('Using moves spends energy. This gauge fills slowly.')
    assert shared['fill_statement_trigger_roles'] == []
    assert witnesses('The Mega Power gauge is full. Use a Plus Move.') == []
    print('Directional fill, pickup terminology, negation, and unrelated-mechanic fixtures passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--check-admission', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.check_admission:
        admit()
        print('Exact authored help decoder and released control-name lineage verified.')
    else:
        print(json.dumps(readback(), allow_nan=False), flush=True)
