"""Compose the exact Academy dawn observer with the existing window-clock host."""

from argparse import ArgumentParser
import json
from pathlib import Path

from build_za_hotel_host_clock import PRIVATE, digest, relink, require
import za_academy_dawn_pair_observer as dawn
import za_academy_packed_lobby_probe_host as base
from za_native_station_profile_diff import bounded_bytes


OUT = PRIVATE / 'za-academy-dawn-pair-host-02'
JOB = 'paldea-unified-za-academy-dawn-pair-build-02'
UNITS = (*base.UNITS, dawn.FNPROF)
ENV, PACKED_ENV, LEAF_ENV = base.ENV, base.PACKED_ENV, base.LEAF_ENV
CAPTURES, INPUT_SCRIPT, STOP = (2189, 4948, 5148), dawn.INPUT_SCRIPT, 5199
pack_observations = base.pack_observations


def fields():
    return {'kind': 'za_academy_native_dawn_pair_host', 'host_composer_sha256': digest(Path(__file__)),
            'clock_and_packed_precedent': base.fields(), 'dawn_pair': dawn.fields(), 'capture_frames': list(CAPTURES)}


def source_changes():
    originals, modified = base.source_changes()
    extra, observer = dawn.prepared()
    require(not modified.keys() & observer.keys() and all(originals[path] == extra[path] for path in originals.keys() & extra.keys()),
            'The dawn observer must extend the exact source set without replacing another authored unit')
    return originals | extra, modified | observer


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
            'The private Academy dawn observer host did not reproduce')
    return exe, report['host_sha256']


def observations(log):
    clock = base.observations(log)
    return clock | {'original_dawn_submission_and_cleanup': dawn.observations(log, clock=clock)}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true')
    args = parser.parse_args()
    originals, modified = source_changes()
    require(modified.keys() == set(UNITS), 'The dawn host must contain exactly its declared authored units')
    if args.build:
        relink(OUT, originals, modified, fields(), private_symbols=base.packed.clock.PRIVATE_SYMBOLS)
    else:
        dawn.self_test()
        print('Academy dawn observation composes with the existing packed window host.')
