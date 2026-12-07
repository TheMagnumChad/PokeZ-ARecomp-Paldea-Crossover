"""Check the three branch instructions identified by the matched floor-choice replay."""

import json

from build_za_hotel_host_clock import digest, require
from za_native_archive_audit import add_cached_tools, branch_destination, staged_main_path
from za_native_hotel_saved_pose_compare import released_report


COMPARE = 'paldea-unified-za-hotel-2f-producer-compare-01'
COMPARE_SHA = '8fa7e7a5e7d72899d2225d47f96c753e8e1b08785be186c781cbd66258a0b89e'
STOCK_MAIN_SHA = '2308530d73b7fea60bb845ad57d9b1f10d3ff213f89c01f73627dc8224f43ef9'
LINKS = ((0x60ECEC, 0x23FACC), (0x23FE20, 0x2461EC), (0x246220, 0x732F24))


def main():
    report = released_report(COMPARE, COMPARE_SHA)
    accepted = {int(row['main_entry_module_offset'], 16): row for row in report['entries']}
    require(report['exact_lobby_read_ordinals'] == {'lobby': [1044], 'stay': []}, 'The sealed floor-choice contrast changed')
    for link, entry in LINKS:
        row = accepted[entry]
        require(row['stay']['entries'] == 0 and f'{link:x}' in row['lobby']['main_link_return_offsets_after_confirm'],
                'The branch was not observed in the accepted floor choice only')
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == STOCK_MAIN_SHA, 'The exact staged Z-A main changed')
    add_cached_tools()
    from nso import Nso

    game = Nso(path)
    start, size = game.text
    results = []
    for link, entry in LINKS:
        call = link - 4
        require(all(start <= offset < start + size and offset % 4 == 0 for offset in (call, link, entry)),
                'A verified targeted code site is outside the stock main text')
        word = game.u32(call)
        direct = word >> 26 == 0x25 and branch_destination(call, word) == entry
        results.append({'call_module_offset': f'{call:x}', 'target_module_offset': f'{entry:x}',
                        'direct_link_to_observed_target': direct,
                        'indirect_link_instruction': (word & 0xfffffc1f) == 0xd63f0000})
    after = path.stat()
    require((after.st_size, after.st_mtime_ns) == (before.st_size, before.st_mtime_ns), 'The staged game image changed')
    print(json.dumps({'floor_comparison_sha256': COMPARE_SHA, 'stock_main_sha256': STOCK_MAIN_SHA,
                      'observed_call_sites': results, 'guest_text_words_interpreted': len(LINKS),
                      'instruction_bytes_exported': False, 'destination_argument_verified': False}), flush=True)


if __name__ == '__main__':
    main()
