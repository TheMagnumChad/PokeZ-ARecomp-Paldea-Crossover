"""Locate the verified Academy reply label in the two scripts already loaded by Talk."""

from hashlib import sha256
import json
import runpy
from time import monotonic

from za_academy_talk_message import CONTROL_SHA, FRAMES, QA_SHA, RUN, TRACE_SHA
from za_native_dawn_script_witness import EXPECTED_MEMBERS
from za_native_hotel_blua_constants import (Archive, INPUT, MAIN, MAIN_PROOF_SHA, MAX_DECODED, PARSER, PARSER_SHA, TARGETS,
                                           _Budget, archive_members, fnv, owner_name, pinned, read_preloaded_member,
                                           report_constants, source_stamp)
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_blua_area_argument import LUA_FORMAT
from za_native_station_profile_diff import bounded_bytes
from za_native_station_third_consent_trace import archive_ranges, history


LABEL_JOB = 'paldea-unified-za-academy-talk-message-02'
LABEL_SHA = '56528b5f0c288e37923f4c655d3e3f570831bff0fcb9e79b1c940e559d43dfc1'
LABEL = 't1_i001_talk_33'


def project_preloaded_labels(run, history_pins, prompt_frame, markers, *, inspect_match=None):
    _, rows, cuts = history(run, history_pins, authored_prefix='unified-za-')
    reads = archive_ranges(rows)
    if sha256(bounded_bytes(PARSER, 128 << 10)).hexdigest() != PARSER_SHA:
        raise ValueError('The cached compiled-script parser changed')
    parser = runpy.run_path(str(PARSER))
    main_proof = pinned(INPUT / 'za-violet-mother-script-compatibility-01.json', MAIN_PROOF_SHA)['za_script_member']
    image = INPUT / 'za/romfs.bin'
    before, budget = source_stamp(image), _Budget()
    budget.deadline = monotonic() + 25
    owners = archive_members(image, before[0], set(map(fnv, TARGETS)), budget)
    reports, decoded = {}, 0
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        for path, (start, width) in TARGETS.items():
            full = [read for read in reads if read[1:3] == (start, start + width) and read[3] < cuts[prompt_frame]]
            if len(full) != 1:
                raise ValueError('Expected one full original script preload before the Talk prompt')
            row, data = read_preloaded_member(archive, path, owners[fnv(path)], [full], main_proof, MAX_DECODED - decoded)
            if data is None or (len(data), row['decoded_sha256']) != EXPECTED_MEMBERS[path]:
                raise ValueError('The decoded script did not match the authenticated original member')
            decoded += len(data)
            report = report_constants(data, parser, markers=markers)
            if report.get('lua_format') != LUA_FORMAT:
                raise ValueError('The exact-tag projection did not validate the Lua format')
            if inspect_match is not None:
                inspect_match(path, data, parser, report)
            reports[path] = report
        if set(archive.opened) != set(map(owner_name, TARGETS)) or source_stamp(image) != before:
            raise ValueError('The original source or exact opened owner scope changed')
    return reports


def probe():
    label = released_report(LABEL_JOB, LABEL_SHA)
    if (label['native_receipt_sha256'], label['unique_visible_prefix_matches'], label['exact_message_label']) != (QA_SHA, 1, LABEL):
        raise ValueError('Expected the uniquely verified native Academy reply label')
    reports = project_preloaded_labels(RUN, (CONTROL_SHA, QA_SHA, TRACE_SHA, 1391, FRAMES), 3220,
                                       {LABEL.encode('ascii'): 'academy_test_reply'})
    return {'kind': 'za_independent_academy_talk_exact_script_label', 'label_report_sha256': LABEL_SHA,
            'exact_label': LABEL, 'preloaded_member_reports': reports, 'handler_or_runtime_binding_verified': False,
            'script_bodies_or_game_words_emitted': False}


if __name__ == '__main__':
    print(json.dumps(probe(), allow_nan=False), flush=True)
