"""Build the bounded native dawn presentation bypass for the private Academy replay."""

from argparse import ArgumentParser
import json
from pathlib import Path

from build_za_hotel_host_clock import PRIVATE, digest, relink, require
import za_academy_dawn_enqueue_host as source
import za_academy_dawn_presentation_skip as skip
from za_native_station_profile_diff import bounded_bytes


READY_SHA = '6f48a7245d7a258a56d32decfd11023828b5ced4d07522506e07965bbc3142bd'
OUT = PRIVATE / 'za-academy-dawn-skip-host-01'
JOB = 'paldea-unified-za-academy-dawn-skip-build-01'
ENV, PACKED_ENV, LEAF_ENV = source.ENV, source.PACKED_ENV, source.LEAF_ENV
UNITS, dawn, enqueue = source.UNITS, source.dawn, source.enqueue
CAPTURES, INPUT_SCRIPT, STOP = (2192, 4095, 4150, 4952, 5152), '900:A:10,4100:STICK_UP:30', 5196
pack_observations, observations = source.pack_observations, skip.observations


def fields():
    return {'kind': 'za_academy_dawn_skip_host', 'host_composer_sha256': digest(Path(__file__)),
            'skip': skip.fields(READY_SHA), 'verification_input': INPUT_SCRIPT, 'capture_frames': list(CAPTURES)}


def select_host(stock):
    release = json.loads(bounded_bytes(PRIVATE / 'runs' / JOB / 'profile.json', 16 << 10))
    report = json.loads(bounded_bytes(OUT / 'receipt.json', 32 << 10))
    exe = OUT / 'lasrecomp.exe'
    require((release['label'], release['status'], release['exit_code']) == (JOB, 'passed', 0)
            and release['lease_released'] and release['all_children_exited']
            and (report['title'], report['version']) == ('Z-A', '2.0.2')
            and report['passed'] and report['offline'] and report['stock_import_symbol_set_matched']
            and report['stock_inputs_unchanged'] and not report['game_module_opened_or_rebuilt'] and not report['native_game_started']
            and (report['stock_host_sha256'], report['expected_unchanged_library_sha256']) == (stock['host_sha256'], stock['library_sha256'])
            and report['compiled_authored_host_units'] == sorted(UNITS)
            and all(report.get(key) == value for key, value in fields().items())
            and exe.resolve(strict=True) == exe and digest(exe) == report['host_sha256'],
            'The exact private Academy dawn bypass host did not reproduce')
    return exe, report['host_sha256']


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true')
    args = parser.parse_args()
    originals, modified = skip.prepared(READY_SHA)
    require(modified.keys() == set(UNITS), 'The skip host must only compile the established authored units')
    if args.build:
        relink(OUT, originals, modified, fields(), private_symbols=skip.PRIVATE_SYMBOLS)
    else:
        skip.self_test()
