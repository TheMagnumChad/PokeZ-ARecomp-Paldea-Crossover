"""Build the scoped lighting overlay on the verified Academy launcher host."""

from argparse import ArgumentParser
import json
from pathlib import Path

from build_za_hotel_host_clock import PRIVATE, digest, relink, require
import za_academy_packed_lobby_probe_host as base
import za_academy_soft_shoulder as lighting
from za_native_station_profile_diff import bounded_bytes


OUT = PRIVATE / 'za-academy-soft-shoulder-host-01'
JOB = 'paldea-unified-za-academy-soft-shoulder-build-01'
ENV, PACKED_ENV, LEAF_ENV = base.ENV, base.PACKED_ENV, base.LEAF_ENV
FLAG = lighting.FLAG


def fields():
    return {'kind': 'za_academy_soft_room_host', 'host_composer_sha256': digest(Path(__file__)),
            'base_host': base.fields(), 'lighting': lighting.fields()}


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
            and report['compiled_authored_host_units'] == sorted(base.UNITS)
            and all(report.get(key) == value for key, value in fields().items())
            and exe.resolve(strict=True) == exe and digest(exe) == report['host_sha256'],
            'The released Academy room lighting host did not reproduce')
    return exe, report['host_sha256']


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true')
    args = parser.parse_args()
    if args.build:
        originals, modified = lighting.prepared()
        require(modified.keys() == set(base.UNITS), 'The lighting overlay must compile only the existing authored units')
        relink(OUT, originals, modified, fields(), private_symbols=base.packed.clock.PRIVATE_SYMBOLS)
    else:
        lighting.self_test()
