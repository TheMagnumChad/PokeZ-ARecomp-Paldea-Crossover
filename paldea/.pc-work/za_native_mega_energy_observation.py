"""Check the Plus classifier against the released, attack-free stock lock-on contrast."""

from hashlib import sha256
import json

from build_za_hotel_host_clock import STOCK, STOCK_RECEIPT_SHA, require
from verify_violet_academy_walk_runtime import completed_run
from za_native_hotel_saved_pose_compare import released_report
from za_native_mega_action_preflight import source_preflight
from za_native_scene_delivery import QA
from za_native_station_profile_diff import MAX_LOG_BYTES, MAX_PROFILE_BYTES, bounded_bytes, profile_identity, read_profile
from za_wild_focus_profile import BRANCHES, WINDOW, controls
from za_wild_load_stack import SEED


PAIR_JOB = 'paldea-unified-za-stock-wild-focus-profile-01'
PAIR_SHA = '36bce07ac51c8eadd37a75eba9f1f3234e992b5d963e9333a8459cd0561b3134'
PINS = {
    'rest': ('ad80df206d4a7437b02ea56cf433bd496aeaf137830837ee937baa9cd70d2cb4',
             'c451e5e12e0030874633dd3e47e273a61b736eb31d8d5d9b6b918f1f6d7e5cc0',
             '01fe444a283079dab1b4e0aaa3c91c493a9ef60d170ffa438f620e41b618cccd'),
    'aim': ('dadbe1e51c41a84911918f3db0f2dbd761d7c612ab67d6229df111a211a4363f',
            '422af60992a8bacb49b09d8eb4cf08862870b133e38a82ca6f57ccecf113fa6e',
            '36e5e8a72fa8ad163d63fcc996a8da5b37a83817a74206c67478d73915cdbcc6'),
}


def probe():
    source = source_preflight()
    pair = released_report(PAIR_JOB, PAIR_SHA)
    require(pair['same_stock_checkpoint_and_build'] is True and pair['profile_window'] == list(WINDOW)
            and all(row == {'rest_count': 0, 'aim_count': 109} for row in pair['capture_preview_counts'].values()),
            'Expected the reviewed matched stock lock-on contrast')
    raw = bounded_bytes(STOCK / 'build-receipt.json', 16 << 10)
    require(sha256(raw).hexdigest() == STOCK_RECEIPT_SHA, 'The retained stock host build receipt changed')
    build = json.loads(raw)
    identity = (SEED, build['host_sha256'], build['library_sha256'])
    roles = ('plus_move_classification_entry', 'mega_success_counter_profile_entry', 'hud_gauge_layout_entry')
    results = {}
    for branch, (control, pin) in zip(BRANCHES, controls(), strict=True):
        run = QA / control['label']
        completed_run(run, f"paldea-unified-za-{control['label']}", control['capture_frames'])
        raw = bounded_bytes(run / 'receipt.json', 16 << 10)
        histogram = bounded_bytes(run / 'fnprof.txt', MAX_PROFILE_BYTES)
        log = bounded_bytes(run / 'game.log', MAX_LOG_BYTES)
        require(tuple(sha256(data).hexdigest() for data in (raw, histogram, log)) == PINS[branch]
                and profile_identity(json.loads(raw), control, pin, WINDOW) == identity,
                'A retained stock replay, recording, or seed receipt changed')
        profile = read_profile(run, WINDOW)
        results[branch] = {role: profile.get(int(source[role], 16), 0) for role in roles}
    require(tuple(results['rest'].values()) == (0, 0, 0) and tuple(results['aim'].values()) == (880, 0, 0),
            'The exact attack-free classification control changed')
    return {'kind': 'za_native_mega_energy_attack_free_control', 'match_receipt_sha256': PAIR_SHA,
            'profile_frames': list(WINDOW), 'entry_counts': results, 'plus_classification_runs_during_lock_on': True,
            'move_execution_or_charge_owner_verified': False, 'debit_or_passive_drain_verified': False,
            'game_payload_or_save_opened_by_check': False}


if __name__ == '__main__':
    print(json.dumps(probe(), allow_nan=False), flush=True)
