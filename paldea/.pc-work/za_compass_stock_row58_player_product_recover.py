"""Recheck the sealed replay01 metadata with its one missing delimiter restored in memory."""

import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import za_compass_stock_row58_player_product as product


row58 = product.row58
RUN = row58.QA / product.RUN
RUN_RECORD = row58.PRIVATE / 'runs' / product.JOB
BUILD_RECORD = row58.PRIVATE / 'runs' / product.BUILD_JOB
PINS = {
    'native_receipt': ('866a588bc370c0540ad6c56f164c7ba9d23e81dd9a47bf86fb33164d6d9adca0', RUN / 'receipt.json'),
    'run_profile': ('5ee44e867d3ad5b14d871ddc6c3925fc357ac5a6ae9d9e709f817e67c66dac31', RUN_RECORD / 'profile.json'),
    'run_child': ('fdbfa437b34557f5c41767f892a3b0bc61158f75bf9d36ea16cd65ce3b5423ad', RUN_RECORD / 'child.log'),
    'build_receipt': ('1088b9c613bbb795caa0de26d151e6714fbf9c3f445bce8086e558495a0d2f79', product.OUT / 'receipt.json'),
    'build_profile': ('92c1b05f9b52b8dddafc1ba5a4abdb75c9feed9d70ad1b798fca809af078f359', BUILD_RECORD / 'profile.json'),
    'function_profile': ('1e6bcf61804b03bca3ecb9862cd3454fe604f92396c3ab064aa2d2101396625c', RUN / 'fnprof.txt'),
    'game_log': ('b8a5d0633b992d1279dac527f3e591b88df27e0fb3ec1aa0534dea740314c361', RUN / 'game.log'),
}
ERROR = 'Expected the exact named-create installation and one closed window'


def sealed(key, cap=32 << 10):
    sha, path = PINS[key]
    return row58.sealed(path, sha, cap)


def verify():
    product.admission()
    receipt, lease, build, built = (json.loads(sealed(key)) for key in ('native_receipt', 'run_profile', 'build_receipt', 'build_profile'))
    control, control_sha = row58.load_control(product.CONTROL)
    host, picker, _, _ = product.controllers()
    host['check_control'](control)
    for record, outcome in ((lease, (product.JOB, 'failed', 1)), (built, (product.BUILD_JOB, 'passed', 0))):
        row58.require((record['label'], record['status'], record['exit_code']) == outcome
                      and record['all_children_exited'] is record['lease_released'] is True, 'The exact closed outcomes changed')

    row58.require(json.loads(sealed('run_child').splitlines()[-1]) == {} and product.FLAG not in receipt
                  and receipt[product.FLAG + '_error'] == ERROR
                  and all(build.get(key) == value for key, value in picker['fields']().items())
                  and all(build[key] is True for key in ('passed', 'offline', 'stock_import_symbol_set_matched', 'stock_inputs_unchanged'))
                  and build['native_game_started'] is build['game_module_opened_or_rebuilt'] is False
                  and build['expected_unchanged_library_sha256'] == row58.STOCK_LIBRARY
                  and row58.profile_identity(receipt, control, control_sha, row58.WINDOW)
                      == (product.SEED, build['host_sha256'], row58.STOCK_LIBRARY), 'The failed wrapper or private build identity changed')
    row58.require(receipt['exit_code'] == 0 and receipt['screenshots'] == len(row58.CAPTURES)
                  and all(receipt[key] is True for key in ('known_host_and_game_library', 'explicit_private_desktop_requested',
                      'seeded_qa_save', 'fresh_private_save', 'source_romfs_unchanged', 'staged_romfs_mounted', 'game_render_series_complete'))
                  and receipt['global_input_or_desktop_switch'] is False and not (RUN / 'data/mods').exists()
                  and receipt[product.SAVE_BOUNDARY] == {'initial_copied_main_sha256': product.SEED,
                      'source_seed_inventory_preserved': True, 'source_seed_receipt_sha256': row58.SEED_RECEIPT,
                      'disposable_autosave_allowed': True}, 'The stock or original signed save guards changed')

    log = sealed('game_log', row58.MAX_LOG_BYTES).decode('utf-8').lower()
    named = product.named
    anchors = (named.INSTALL, picker['PRESENCE'].BUILD_PREFIX, '[qa-stock-named-create-begin] ', named.PREFIX, product.MARKER, named.END)
    rows = [line for line in log.splitlines() if line.startswith(anchors)]
    joined = re.compile(rf'({re.escape(product.MARKER)}[01](?: [01]){{8}})({re.escape(named.END)}[0-9]{{1,3}}(?: [0-9]{{1,3}}){{3}} [01])')
    row58.require(log.count('[input] scripted run: keyboard, mouse and controllers ignored') == 1
                  and len(rows) == 9 and sum(bool(joined.fullmatch(line)) for line in rows) == 1
                  and bool(joined.fullmatch(rows[-1])), 'The one exact joined physical log row changed')
    try:
        product.readback('\n'.join(rows), None)
    except ValueError as error:
        row58.require(str(error) == ERROR, 'The original parser refused a different gate')
    else:
        raise ValueError('The original malformed log unexpectedly parsed')
    counts = product.readback('\n'.join([*rows[:-1], *joined.fullmatch(rows[-1]).groups()]), None)
    sealed('function_profile', 1 << 20)
    histogram = row58.read_profile(RUN, row58.WINDOW).get(named.ENTRY, 0)
    row58.require(product.classify(counts, histogram)['exact_row58_player_product_chara_logic_verified']
                  and all(value == 1 for value in counts['player_product_counts'].values()), 'The independent exact Player control changed')
    return {'sha256': {key: pin for key, (pin, _) in PINS.items()}, 'stock_host_sha256': build['host_sha256'],
            'stock_library_sha256': row58.STOCK_LIBRARY, 'signed_seed_sha256': product.SEED, 'control_sha256': control_sha,
            'wrapper_status': lease['status'], 'wrapper_exit': lease['exit_code'], 'all_children_exited': lease['all_children_exited'],
            'lease_released': lease['lease_released'], 'native_exit': receipt['exit_code'], 'sealed_original_save_guard_verified': True,
            'reconstructed_delimiters': 1, 'window': list(row58.WINDOW), 'create_entry_histogram': histogram,
            'player_changed_to_nonzero': counts['name_counts']['player']['changed_to_nonzero'],
            'player_product_counts': counts['player_product_counts'], 'field_receiver_equality_verified': False}


if __name__ == '__main__':
    print(json.dumps(verify(), allow_nan=False), flush=True)
