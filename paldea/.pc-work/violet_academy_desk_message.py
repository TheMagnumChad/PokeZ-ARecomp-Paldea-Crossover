"""Identify the original Violet receptionist greeting by its displayed question."""

from hashlib import sha256
import json

from violet_academy_desk_message_owner import DESK_READ
from violet_estate_nemona_message import check_pair
from violet_retained_field_owners import PRIVATE
from violet_scene_academy_fieldnpc_template import DESK_PIN, reviewed_reads
from violet_scene_academy_return_anchor import INDEX_SHA
from violet_scene_enrollment_attribution import bounded, require


JOB = 'paldea-violet-acad-original-desk-message-owner-01'
JOB_SHA = '29bf953ded81e89b1084139df1490db23ea3b5c67e95cf4cc9de6f76e535d046'
OWNER = 'arc/messagedatEnglishscriptschool_reception.tbl.trpak'
TABLE = 'message/dat/English/script/school_reception.tbl'
SUFFIX_SHA = 'd631d71f361b4de7a0d107a65a967296a90c4bbc7f839a65f6cd8d8777ea5c43'


def probe():
    directory = PRIVATE / 'runs' / JOB
    raw, _ = bounded(directory / 'child.log', 16 * 1024)
    slot, _ = bounded(directory / 'profile.json', 16 * 1024)
    receipt, slot_receipt = json.loads(raw), json.loads(slot)
    require(sha256(raw).hexdigest() == JOB_SHA
            and (slot_receipt['label'], slot_receipt['status'], slot_receipt['exit_code']) == (JOB, 'passed', 0)
            and slot_receipt['all_children_exited'] is True and slot_receipt['lease_released'] is True
            and (receipt['owner'], receipt['source_index_sha256'], receipt['desk_trace_sha256'],
                 receipt['pack_payloads_opened']) == (OWNER, INDEX_SHA, DESK_PIN[1], 0),
            'academy_reception_message_owner_receipt_changed')
    reads, cuts, _ = reviewed_reads()
    require(cuts == receipt['reviewed_capture_cuts_ms'], 'academy_reception_message_cuts_changed')
    return check_pair(TABLE, OWNER, DESK_READ[1:3], JOB_SHA, reads['desk_through_f04680'], cuts,
                      trace_sha=DESK_PIN[1], display_sha=SUFFIX_SHA, prefix_length=None, fragment_length=27)


if __name__ == '__main__':
    print(json.dumps(probe(), separators=(',', ':')), flush=True)
