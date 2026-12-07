"""Locate and verify stock English form labels against exact encounter identities."""

from argparse import ArgumentParser
import json
import re
from time import monotonic

from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_trace_packs import INPUT, load_archive_index


NAME_BANK = re.compile(r'arc/ik_messagedatEnglishcommon([a-z0-9_]{1,60})\.tbl\.trpak\Z', re.IGNORECASE)
FORM_BANK = re.compile(r'form|pattern|vivillon|pokemon|mons|zukan|pokedex', re.IGNORECASE)
CATALOGUE_JOB = 'paldea-za-compass-vivillon-pattern-name-catalogue-01'
CATALOGUE_SHA = '32b82ac9dc4829e5e6a4948cc3bbd04e9f60a8878a34a67a0b14d0fa7fbbbeff'
READBACK_JOB = 'paldea-za-compass-vivillon-pattern-name-readback-01'
READBACK_SHA = 'eebf4ad4f19cbf1b4be65aabb6b19e29d46d924f2ec735486e8fa233071236b3'
BANK = 'ik_message/dat/English/common/zkn_form'
OWNER = 'arc/ik_messagedatEnglishcommonzkn_form.tbl.trpak'
KNOWN_FORM_NAMES = {'fancy', 'fancy pattern', 'poké ball pattern', 'poke ball pattern'}
FORM_KEY = re.compile(r'(?:^|[_-])0*(665|666|707|708)[_-]0*(18|19)(?:[_-]|$)')
EXACT_LABELS = ('ZKN_FORM_665_018', 'ZKN_FORM_665_019', 'ZKN_FORM_666_018', 'ZKN_FORM_666_019')


def banks(starts, names):
    found = []
    for name, lo, hi in zip(names, starts[:-1], starts[1:], strict=True):
        match = NAME_BANK.fullmatch(name) if name else None
        if match and FORM_BANK.search(match[1]):
            found.append({'bank': match[1], 'owner': name, 'packed_bytes': hi - lo})
        if len(found) > 32:
            raise ValueError('English form-name candidate limit exceeded')
    return found


def probe():
    deadline = monotonic() + 0.78
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('The offline input receipt changed')
    image = INPUT / 'za/romfs.bin'
    before = source_stamp(image)
    starts, names, _, _ = load_archive_index(image)
    result = banks(starts, names)
    if before != source_stamp(image) or monotonic() >= deadline:
        raise ValueError('The stock form-name catalogue exceeded its time or unchanged input scope')
    return {'kind': 'za_compass_stock_english_form_name_catalogue', 'candidate_owners': result,
            'pack_payloads_read': 0, 'exact_form_display_name_verified': False}


def candidate_keys(names, matched):
    return [{'label': name, 'known_pattern_name_match': index in matched}
            for index, name in enumerate(names) if index in matched or FORM_KEY.search(name)]


def readback(exact=False):
    deadline = monotonic() + 0.78
    from add_delibitite_messages import labels, message
    from probe_world_resources import _Budget, fnv
    from violet_scene_dependencies import Archive
    from violet_scene_room_family import read_member
    from za_native_hotel_elevator_message import exact_question
    from za_native_hotel_saved_pose_compare import released_report

    prior = released_report(CATALOGUE_JOB, CATALOGUE_SHA)
    owners = [row for row in prior['candidate_owners'] if row['owner'] == OWNER]
    if prior['pack_payloads_read'] != 0 or owners != [{'bank': 'zkn_form', 'owner': OWNER, 'packed_bytes': 29280}]:
        raise ValueError('The exact localized form catalogue entry changed')
    if exact:
        verified = released_report(READBACK_JOB, READBACK_SHA)
        if tuple(row['label'] for row in verified['candidates']) != EXACT_LABELS:
            raise ValueError('The released four exact game form labels changed')
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('The offline input receipt changed')
    image = INPUT / 'za/romfs.bin'
    before = source_stamp(image)
    budget = _Budget()
    budget.deadline = deadline
    pair = {}
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        if archive.packs[fnv(OWNER)][1] != 29280:
            raise ValueError('The exact local form bank width changed')
        archive.read_pack(OWNER, maximum_width=29280)
        for ext in ('tbl', 'dat'):
            _, data, refusal = read_member(archive, OWNER, fnv(f'{BANK}.{ext}'), 256 << 10)
            if refusal:
                raise ValueError('The exact paired form-name table and text members were not admitted')
            pair[ext] = data
    names = [label for label, _ in labels(pair['tbl'])]

    def named_pattern(text):
        return text.casefold() in KNOWN_FORM_NAMES

    terminal = 'msg_zkn_form_max' if names[-1:] == ['msg_zkn_form_max'] else None
    geometry = exact_question(pair['tbl'], pair['dat'], terminal_label=terminal, text_matches=named_pattern,
                              leaf_cap=256 << 10, record_cap=4096, unit_cap=1024, include_match_indices=True)
    candidates = candidate_keys(names[:geometry['typed_label_and_text_record_count']], geometry['match_indices'])
    if len(candidates) > 12 or before != source_stamp(image) or monotonic() >= deadline:
        raise ValueError('The localized form name exceeded its scope')
    if exact:
        if tuple(row['label'] for row in candidates) != EXACT_LABELS:
            raise ValueError('The four current exact game form labels changed')
        classified = {}
        for label in EXACT_LABELS:
            value = message(pair['dat'], names.index(label))[0]
            if not value.endswith('\0'):
                raise ValueError('The exact stock name record lost its terminator')
            word = ' '.join(value[:-1].split()).casefold()
            classified[label] = word if word in KNOWN_FORM_NAMES else 'empty' if not word else 'other_display_text'
        return {'kind': 'za_compass_stock_english_form_name_by_exact_key', 'candidate_receipt_sha256': READBACK_SHA,
                'known_name_or_state_by_label': classified, 'only_allowlisted_names_emitted': True}
    return {'kind': 'za_compass_stock_english_form_name_candidates', 'catalogue_sha256': CATALOGUE_SHA,
            'record_count': geometry['typed_label_and_text_record_count'], 'candidates': candidates,
            'raw_messages_emitted': False, 'exact_form_name_requires_key_attribution': True}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--readback', action='store_true')
    mode.add_argument('--exact', action='store_true')
    assert banks([16, 32, 64], ['arc/ik_messagedatEnglishcommonformname.tbl.trpak',
                                'arc/ik_messagedatJapanesecommonformname.tbl.trpak'])[0]['bank'] == 'formname'
    assert candidate_keys(['ZKN_FORM_0666_018', 'OTHER', 'NO_MATCH'], [1]) == [
        {'label': 'ZKN_FORM_0666_018', 'known_pattern_name_match': False},
        {'label': 'OTHER', 'known_pattern_name_match': True}]
    args = parser.parse_args()
    print(json.dumps(readback(exact=args.exact) if args.readback or args.exact else probe()), flush=True)
