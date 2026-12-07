"""Follow the first verified Violet Plus-state store within the same caller window."""

from hashlib import sha256
import json
import sys

from verify_violet_academy_plus_consumer import HOST_SHA, RUN_SHA, verify
from violet_academy_plus_caller import completed
from violet_scene_enrollment_attribution import bounded, require


PRIOR_JOB = 'paldea-violet-academy-plus-consumer-01'
PRIOR_SHA = 'bde6f2237fc2bec431d72a4b34322d6203c7399e8d601e36520dd6ba9cd80d75'


def prior_result():
    log = completed(PRIOR_JOB).with_name('child.log')
    raw, _ = bounded(log, 4096)
    require(sha256(raw).hexdigest() == PRIOR_SHA, 'violet_plus_first_store_prior_result_changed')
    result = json.loads(raw)
    require(result['kind'] == 'violet_academy_plus_stock_caller_classifier'
            and (result['native_run_receipt_sha256'], result['private_build_receipt_sha256']) == (RUN_SHA, HOST_SHA)
            and result['bounded_exact_main_callers'] == 1 and result['exact_static_full_key_import_link'] is True
            and result['local_npad_output_alias_proven'] is True and result['button_lane_read'] is True
            and result['button_lane_written_by_first_store'] is True and result['exact_plus_bit_operation'] is None,
            'violet_plus_first_store_prior_scope_changed')
    return result


def main():
    prior = prior_result()
    current = verify(follow_store=True)
    first_store = current.pop('first_store_followup', None)
    require(current == prior and first_store is not None, 'violet_plus_first_store_caller_reproof_changed')
    if first_store['same_cell_exact_plus_operation']:
        next_relation = 'title_action_receiver_of_the_verified_local_plus_test'
    elif first_store['reloaded_value_passed_to_first_call']:
        next_relation = 'first_call_receiving_the_same_cell_reload'
    elif first_store['destination_shape'] != 'unresolved':
        next_relation = 'first_reader_of_the_verified_store_destination_outside_the_scoped_window'
    else:
        next_relation = 'effective_address_at_the_verified_first_store_unresolved'
    return {'kind': 'violet_academy_plus_same_cell_store_followup', 'prior_classifier_sha256': PRIOR_SHA,
            'native_run_receipt_sha256': RUN_SHA, 'private_build_receipt_sha256': HOST_SHA,
            'first_store': first_store, 'next_relation': next_relation, 'mount_callback_or_attachment_established': False}


if __name__ == '__main__':
    if len(sys.argv) != 1:
        raise SystemExit('Verify only the exact admitted first Plus-state store.')
    print(json.dumps(main()), flush=True)
