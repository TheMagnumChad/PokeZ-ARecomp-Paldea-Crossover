"""Compose the read-only enqueue witness with the released Academy dawn host."""

from argparse import ArgumentParser
import json
from pathlib import Path

from build_za_hotel_host_clock import PRIVATE, digest, relink, require
import za_academy_packed_lobby_probe_host as base
import za_academy_dawn_enqueue_observer as enqueue
from za_native_station_profile_diff import bounded_bytes


OUT = PRIVATE / 'za-academy-dawn-enqueue-host-01'
JOB = 'paldea-unified-za-academy-dawn-enqueue-build-01'
UNITS = (*base.UNITS, enqueue.FNPROF)
ENV, PACKED_ENV, LEAF_ENV = base.ENV, base.PACKED_ENV, base.LEAF_ENV
CAPTURES, INPUT_SCRIPT, STOP = (2190, 4949, 5149), enqueue.pair.INPUT_SCRIPT, 5198
pack_observations = base.pack_observations
dawn = enqueue.pair


def fields():
    return {'kind': 'za_academy_dawn_enqueue_host', 'host_composer_sha256': digest(Path(__file__)),
            'base_host': base.fields(), 'enqueue': enqueue.fields(), 'capture_frames': list(CAPTURES)}


def source_changes():
    originals, modified = base.source_changes()
    extra, observer = enqueue.prepared()
    require(not modified.keys() & observer.keys() and all(originals[path] == extra[path] for path in originals.keys() & extra.keys()),
            'The read-only enqueue witness must use the same pinned runtime sources')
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
            'The released read-only enqueue host did not reproduce')
    return exe, report['host_sha256']


def observations(log):
    clock = base.observations(log)
    return clock | {'original_dawn_submission_and_cleanup': enqueue.observations(log, clock=clock)}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true')
    args = parser.parse_args()
    originals, modified = source_changes()
    require(modified.keys() == set(UNITS), 'The enqueue host must only compile the declared authored units')
    if args.build:
        relink(OUT, originals, modified, fields(), private_symbols=base.packed.clock.PRIVATE_SYMBOLS)
    else:
        enqueue.self_test()
        print('The read-only enqueue witness composes with the released Academy clock and cleanup observers.')
