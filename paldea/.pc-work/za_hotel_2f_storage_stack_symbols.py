"""Label only the validated guest entries in the exact stock lobby read stack."""

import json

from build_za_hotel_host_clock import digest, require
from story_avatar_uniform_trace import pinned
from verify_violet_academy_walk_runtime import completed_run
from za_hotel_2f_sdk_request_symbols import enclosing_symbols, inspect_sdk
from za_hotel_2f_storage_stack import OUT, RUN
from za_native_archive_audit import INPUT, add_cached_tools, staged_main_path
from za_native_scene_delivery import QA


RECEIPT_SHA = '21033dba4a34043817ffa9e28a5fa94cf8cfbadcf612b19bb8261be9e61457dd'
HOST_RECEIPT_SHA = 'bbdf47c51d98b5ec51893aad8cf9211e315f808bc8fdc21a51c2be833f58073c'
CAPTURES = [5590, 5850, 5995, 6040, 6180, 6470]


def read_verified_stack():
    path = QA / RUN
    completed_run(path, f'paldea-unified-za-{RUN}', CAPTURES)
    receipt = pinned(path / 'receipt.json', RECEIPT_SHA)
    host = pinned(OUT / 'receipt.json', HOST_RECEIPT_SHA)
    obs = receipt['hotel_2f_storage_request']
    identity = receipt['hotel_2f_choice_identity']
    require(receipt['global_input_or_desktop_switch'] is False and obs['clock']['exact_destination_read'] is True
            and obs['host_unwind']['exact_known_sdk_caller_present'] is True and obs['host_unwind']['main_entries'] == 5
            and host['stock_import_symbol_set_matched'] is True and host['host_sha256'] == identity['host_sha256']
            and host['expected_unchanged_library_sha256'] == identity['library_sha256'],
            'Expected the exact hidden stock lobby read and verified game stack')
    rows = obs['host_unwind']['translated_guest_entries']
    require(len(rows) == 12 and len({row['depth'] for row in rows}) == len(rows), 'The preserved stack entries changed')
    return rows


def main():
    rows = read_verified_stack()
    sites = {module: {str(row['depth']): int(row['entry_module_offset'], 16) for row in rows if row['module'] == module}
             for module in ('sdk', 'main')}
    sdk_symbols = inspect_sdk(INPUT / 'za/exefs/sdk', sites['sdk'])
    main_path = staged_main_path()
    before, main_sha = main_path.stat(), digest(main_path)
    add_cached_tools()
    from nso import Nso

    game = Nso(main_path)
    require(0 <= len(game.syms) <= 200_000, 'Unexpectedly large game dynamic symbol table')
    main_symbols = enclosing_symbols(game.syms, game.text, sites['main'])
    after = main_path.stat()
    require((after.st_size, after.st_mtime_ns) == (before.st_size, before.st_mtime_ns), 'The staged game image changed')
    metadata = {'sdk': sdk_symbols, 'main': main_symbols}
    print(json.dumps({'storage_stack_receipt_sha256': RECEIPT_SHA, 'main_sha256': main_sha,
                      'main_build_id': game.build_id, 'text_disassembled_or_search_scanned': False,
                      'entries': [row | {'dynamic_symbol': metadata[row['module']][str(row['depth'])]} for row in rows],
                      'native_destination_dispatch_verified': False}), flush=True)


if __name__ == '__main__':
    main()
