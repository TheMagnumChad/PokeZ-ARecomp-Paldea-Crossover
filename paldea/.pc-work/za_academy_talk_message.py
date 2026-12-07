"""Identify the message label for the one verified independent Academy Talk reply."""

import json
from struct import unpack_from
from time import monotonic

from add_delibitite_messages import labels
from za_native_hotel_elevator_message import (
    Archive, INPUT, LEAF_CAP, OWNER, PACK_BYTES, SAFE_LABEL, TABLE, TABLE_KEY, TEXT, TEXT_KEY, _Budget,
    archive_members, archive_ranges, exact_question, fnv, history, member_coverage, read_member, source_stamp,
)


RUN = 'academy-stock-actor-talk-01'
CONTROL_SHA = 'c8075ae286be28393b5eb36c774b24719be90184d24bf6ee214f9f5d580f9bc3'
QA_SHA = 'f319e21da64662293f00c09a27a35410f9b71c6c73c82322dd089200b10099cb'
TRACE_SHA = '8a5ba6010611511a13e54e11a53652569f5fcded1060481ab03b05ca45078b5e'
FRAMES = {3220: '0a20a405397d217322444caebda208a3d3dce3e4439601cc6da839b68e5a55b1',
          3390: '5b8ae7f61b5fbbc8003e9d3bead5fbb5365c9be5bbc651fca320a7a688871717'}
START, READ_ORDINAL, READ_MS = 1267459504, 1389, 57323
VISIBLE_PREFIX = 'Have you really got the time to be slacking off,'


def main():
    _, rows, cuts = history(RUN, (CONTROL_SHA, QA_SHA, TRACE_SHA, 1391, FRAMES), authored_prefix='unified-za-')
    reads = archive_ranges(rows)
    if ([(ordinal, start, stop, millis) for ordinal, start, stop, millis in reads
         if start < START + PACK_BYTES and START < stop] != [(READ_ORDINAL, START, START + PACK_BYTES, READ_MS)]
            or not cuts[3220] < READ_MS < cuts[3390]):
        raise ValueError('Expected the exact whole dialogue owner between the verified prompt and reply')

    image = INPUT / 'za/romfs.bin'
    before = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 16
    owners = archive_members(image, before[0], {TABLE_KEY, TEXT_KEY}, budget)
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        if (archive.packs.get(fnv(OWNER)) != (START, PACK_BYTES) or
                any(owners[key] != [OWNER] for key in (TABLE_KEY, TEXT_KEY))):
            raise ValueError('The verified dialogue pair no longer has the exact shared native owner')
        archive.read_pack(OWNER, maximum_width=PACK_BYTES)
        members = []
        for path, key in ((TABLE, TABLE_KEY), (TEXT, TEXT_KEY)):
            coverage = member_coverage(archive, OWNER, path, reads)
            entry, payload, refusal = read_member(archive, OWNER, key, LEAF_CAP)
            if refusal or not coverage or entry['encoded_bytes'] != coverage['encoded_size']:
                raise ValueError('A dialogue member lacked verified native coverage')
            members.append(payload)
        try:
            proof = exact_question(*members, text_matches=lambda display: display.startswith(VISIBLE_PREFIX),
                                   terminal_label='msg_t1_i001_max')
        except ValueError as error:
            if str(error) != 'message_pair_count_or_section_refused':
                raise
            names = [name for name, _ in labels(members[0])]
            languages, lines, size, key, section = unpack_from('<HHIII', members[1])
            proof = {'exact_question_matches': None, 'exact_message_label': None, 'layout_scope_refused': {
                'sections': languages, 'text_rows': lines, 'label_rows': len(names), 'unique_labels': len(set(names)),
                'safe_label_count': sum(bool(SAFE_LABEL.fullmatch(name)) for name in names),
                'terminal_label_candidate': names[-1] if len(names) == lines + 1 and SAFE_LABEL.fullmatch(names[-1]) else None,
                'section_bytes': size, 'text_bytes': len(members[1]), 'zero_key': key == 0, 'section_offset': section}}
        if set(archive.opened) != {OWNER} or archive.total_read != PACK_BYTES or source_stamp(image) != before:
            raise ValueError('The dialogue audit input or read scope changed')
    print(json.dumps({'kind': 'za_independent_academy_talk_message_label', 'native_receipt_sha256': QA_SHA,
                      'owner_trace_ordinal': READ_ORDINAL, 'unique_visible_prefix_matches': proof['exact_question_matches'],
                      'exact_message_label': proof['exact_message_label'],
                      'layout_scope_refused': proof.get('layout_scope_refused'), 'dialogue_payload_emitted': False}), flush=True)


if __name__ == '__main__':
    main()
