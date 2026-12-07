"""Find the two verified greeting candidates in the original scripts loaded by Driver Talk."""

import json

from za_academy_driver_message import HISTORIES, TALK
from za_academy_talk_script_binding import project_preloaded_labels, released_report


JOB = 'paldea-unified-za-academy-driver-message-04'
PROOF_SHA = '0e18497c18328008d2796f07dc5b7b399cbbb68a659f58f98bd52fee7c854368'
TAXI_LABELS = {'msg_taxi_01': 0, 'msg_taxi_07': 2}


def probe():
    reply = released_report(JOB, PROOF_SHA)
    candidates = {row['message_label']: row['zero_based_message_index'] for row in reply['tied_candidates']}
    if (reply['talk_receipt_sha256'], reply['exact_question_matches'], candidates) != (HISTORIES[TALK][1], 2, TAXI_LABELS):
        raise ValueError('Expected the two exact validated candidates for the displayed Driver greeting')
    reports = project_preloaded_labels(TALK, HISTORIES[TALK], 3220, {label.encode('ascii'): label for label in TAXI_LABELS})
    return {'kind': 'za_independent_academy_driver_taxi_script_labels', 'candidate_report_sha256': PROOF_SHA,
            'preloaded_member_reports': reports, 'handler_or_runtime_binding_verified': False,
            'script_bodies_or_game_words_emitted': False}


if __name__ == '__main__':
    print(json.dumps(probe(), allow_nan=False), flush=True)
