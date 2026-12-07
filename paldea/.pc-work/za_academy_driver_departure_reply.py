"""Prepare the authored Academy acceptance reply on the verified taxi departure branch."""

from hashlib import sha256
import json

from za_academy_driver_authored_replies import (REPLIES, TABLE, TAIL, TEXT, crypt, fingerprints, geometry,
                                               original_taxi_pair, record, replace_decline, replace_reply)
from za_academy_driver_decline_profile import QA, checked_registry, frame_digest
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_profile_diff import bounded_bytes
from za_paldea_world_qa import sealed_receipt


GARE_RUN = 'academy-driver-gare-01'
GARE_RECEIPT = '3b8e8c1483dac6513419f1414410623a22fc67626444c9711c251d2c8c43193f'
DEPARTURE_FRAME = '644842601db276abb33774c9cc28ef2c6b732602b90018ea6e8bb82291836330'
STOCK_REPLY_SHA = '0d189b1b869855cfcf83e3ba4c922ebf08e9fbeb2d2ea8d862a3c07f63fe4328'
DEPARTURE_JOB = 'paldea-unified-za-acad-driver-departure-reply-01'
DEPARTURE_SHA = '1aa4a63a976454e3a4f2b78da6663890ecb8df847459a1e17bf4bb44e4f616bc'
AMBIGUOUS_ROWS = [{'ordinal': 64, 'label': 'msg_taxi_02'}, {'ordinal': 95, 'label': 'msg_taxi_01_start'}]
ATTRIBUTION_RUN = 'acad-two-head-depart-01'
ATTRIBUTION_SHA = '5d77b13cce04716e9524e360f9c6958aa1e80ce9d6aadabdff6cd168df5ad44d'
ATTRIBUTION_FRAME = '57174f51e6af6753a05391c45ecc8344626c388a00991643bbead2b8c88799ca'
ACCEPT_ROW = AMBIGUOUS_ROWS[1]


def attribution_assets():
    proof = released_report(DEPARTURE_JOB, DEPARTURE_SHA)
    if (proof['exact_reply_candidates'] != AMBIGUOUS_ROWS or proof['private_replacement'] is not None
            or proof['source_receipt_sha256'] != GARE_RECEIPT or proof['source_frame_sha256'] != DEPARTURE_FRAME):
        raise ValueError('Expected both original identical Driver departure candidates')
    files = replace_decline(*original_taxi_pair())
    for choice, reply in zip(AMBIGUOUS_ROWS, ('Academy departure check.', REPLIES['paldea_driver_yes']), strict=True):
        files = replace_reply(files[TEXT], files[TABLE], choice['ordinal'], choice['label'], STOCK_REPLY_SHA, reply)
    return files


def verified_acceptance_assets():
    receipt = sealed_receipt(ATTRIBUTION_RUN, ATTRIBUTION_SHA)
    cast = receipt['academy_two_actor_visual_control']
    frame = bounded_bytes(QA / ATTRIBUTION_RUN / 'data/za/build/frames/frame_06320.png', 16 * 1024**2)
    if (receipt['status'] != 'passed' or receipt['same_complete_save_and_party'] is not True
            or receipt['global_input_or_desktop_switch'] is not False
            or cast['exact_departure_attribution_pair_delivered'] is not True
            or cast['exact_outfit_core_delivered'] is not True or sha256(frame).hexdigest() != ATTRIBUTION_FRAME):
        raise ValueError('Expected the assessed acceptance reply in the same fitted Academy profile')
    # The original refusal row is also the paid ride's farewell.
    return replace_reply(*original_taxi_pair(), ACCEPT_ROW['ordinal'], ACCEPT_ROW['label'],
                         STOCK_REPLY_SHA, REPLIES['paldea_driver_yes'])


def departure_reply():
    checked_registry(sealed_receipt(GARE_RUN, GARE_RECEIPT))
    if frame_digest(QA / GARE_RUN, 6500) != DEPARTURE_FRAME:
        raise ValueError('Expected the reviewed native Gare acceptance prompt')
    dat, tbl = original_taxi_pair()
    labels, entries = geometry(dat, tbl, TAIL)
    candidates = [{'ordinal': ordinal, 'label': labels[ordinal][0]} for ordinal, entry in enumerate(entries)
                  if sha256(crypt(record(dat, entry)[1], ordinal)).hexdigest() == STOCK_REPLY_SHA]
    receipt = {'source_receipt_sha256': GARE_RECEIPT, 'source_frame_sha256': DEPARTURE_FRAME,
               'exact_reply_candidates': candidates, 'private_replacement': None,
               'native_render_verified': False, 'authored_yes_no_menu_verified': False}
    if len(candidates) != 1:
        return {}, receipt
    choice, = candidates
    files = replace_reply(dat, tbl, choice['ordinal'], choice['label'], STOCK_REPLY_SHA, REPLIES['paldea_driver_yes'])
    receipt['private_replacement'] = fingerprints(files)
    return files, receipt


if __name__ == '__main__':
    print(json.dumps(departure_reply()[1], separators=(',', ':')), flush=True)
