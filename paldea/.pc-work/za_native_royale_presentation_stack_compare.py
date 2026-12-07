"""Compare sealed Royale, Dawn, lobby and Gare host stack observations."""

from argparse import ArgumentParser
import json

from build_za_hotel_host_clock import PRIVATE, require
from za_native_field_members import receipt
from za_native_royale_trainer_pass_qa import QA, pinned_metadata


RUNS = {
    'royale': ('stock-royale-ee140-approach-01', '8d6ce27f162f28073949afa42e7ba09d1febccc367ff6d3dbb5e734fdbba7a1d'),
    'dawn': ('stock-ordinary-dawn-stack-01', 'b1ebb37952fd971a20237f40758d64828b514b1076171cb620cf1a2d4586b62e'),
    'lobby': ('hotel-2f-storage-stack-01', '21033dba4a34043817ffa9e28a5fa94cf8cfbadcf612b19bb8261be9e61457dd'),
    'gare': ('academy-gare-boot-stack-01', 'f9dafb5dbedae42284209d508316a44089655b651b959a761557ffed9f609aeb'),
}
WILD_JOB = 'paldea-unified-za-stock-wild-load-stack-verify-02'
WILD_SHA = '061475e45bb15261685cc52e9a285c0f316cf243d5f75c866912e8d1748f8905'


def release(job, filename, pin):
    ran = receipt(PRIVATE / 'runs' / job / 'profile.json')
    require((ran['label'], ran['status'], ran['exit_code']) == (job, 'passed', 0)
            and ran['all_children_exited'] is True and ran['lease_released'] is True,
            'Expected a completed observation with an ordinary lease release')
    return pinned_metadata(filename, pin)


def entries(rows):
    return [(row['module'], row['entry_module_offset']) for row in rows]


def compare(royale, dawn, lobby, gare, wild):
    require(len(royale) == 12 and royale == dawn == lobby and len(wild) == 6
            and all(entries(rows) == entries(royale) for rows in wild),
            'The exact normalized ordinary presentation stacks no longer agree')
    here, boot = entries(royale), entries(gare)
    require(len(boot) == 13 and here[:5] == boot[:5] and here[-3:] == boot[-3:]
            and all(module == 'main' for module, _ in here[5:-3] + boot[5:-3])
            and set(here[5:-3]).isdisjoint(boot[5:-3]), 'The exact Gare boot stack differs from its verified shape')
    return {'royale_dawn_lobby_exact_depth_and_entry_matches': len(here), 'wild_exact_ordered_entry_matches': len(wild),
            'shared_with_gare_sdk_prefix': here[:5], 'shared_with_gare_worker_suffix': here[-3:],
            'royale_async_loader_middle': here[5:-3], 'gare_boot_reader_middle': boot[5:-3],
            'trainer_admission_entry_verified': False}


def main():
    reports = {role: release(f'paldea-unified-za-{label}', QA / label / 'receipt.json', pin)
               for role, (label, pin) in RUNS.items()}
    require(all(report['exit_code'] == 0 and report['global_input_or_desktop_switch'] is False
                for report in reports.values()), 'An exact native observation lost its release or desktop witness')
    wild = release(WILD_JOB, PRIVATE / 'runs' / WILD_JOB / 'child.log', WILD_SHA)['native_exact_requests']
    report = compare(reports['royale']['royale_ee140_stack']['host_unwind_game_entries'],
                     reports['dawn']['dawn_storage_stack']['host_unwind_game_entries'],
                     reports['lobby']['hotel_2f_storage_request']['host_unwind']['translated_guest_entries'],
                     reports['gare']['gare_jump_boot_stack']['translated_guest_entries'],
                     [request['guest_entries'] for request in wild])
    print(json.dumps({'kind': 'za_royale_presentation_stack_compare',
                      'receipt_sha256': {role: pin for role, (_, pin) in RUNS.items()} | {'wild': WILD_SHA}, **report}), flush=True)


def self_test():
    def witness(module, names):
        return [{'depth': depth, 'module': module, 'entry_module_offset': name} for depth, name in enumerate(names)]

    sdk = witness('sdk', 'abcde')
    tail = witness('main', 'f') + witness('sdk', 'gh')
    worker = sdk + witness('main', 'ijkl') + tail
    boot = sdk + witness('main', 'mnopq') + tail
    wild = [[row | {'depth': row['depth'] + 1} for row in worker]] * 6
    assert compare(worker, worker, worker, boot, wild)['royale_dawn_lobby_exact_depth_and_entry_matches'] == 12
    try:
        compare(worker, wild[0], worker, boot, wild)
    except ValueError:
        pass
    else:
        raise AssertionError('Different Dawn stack depths were accepted')
    print('Synthetic exact-depth and normalized-prefix/suffix checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else main)()
