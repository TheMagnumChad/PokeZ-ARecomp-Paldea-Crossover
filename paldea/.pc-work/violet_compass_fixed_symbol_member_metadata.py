"""Read only the two exact stock fixed-symbol member envelopes after the failed join."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import violet_compass_fixed_symbol_join as join


FAILED_JOB = 'paldea-violet-compass-fixed-symbol-join-01'
FAILED_LOG = '13ba491ba7fd89c0b779a98b971babbac53a80ade64b731cf954a69d6cd884f3'
FAILED_STATUS = '7005d36e8c6b3187af585ca44ec72a1ee118bb1459c29431f24cfa75943191e2'
FAILED_SOURCE = 'c49b80db4458f512d671a71cdfcf3203de5e4a30701a0068b055b56fa11c54c1'


def admission():
    extent = join.admission()
    folder = join.PRIVATE / 'runs' / FAILED_JOB
    status = join.inventory.metadata(folder / 'profile.json', FAILED_STATUS)
    log = folder / 'child.log'
    source = Path(__file__).resolve().with_name('violet_compass_fixed_symbol_join.py')
    join.require(Path(join.__file__).resolve() == source, 'The original join source location changed')
    for path, digest in ((log, FAILED_LOG), (source, FAILED_SOURCE)):
        join.require(path.resolve(strict=True) == path and 0 < path.stat().st_size <= 32 << 10
                     and sha256(path.read_bytes()).hexdigest() == digest, 'The exact failed join evidence changed')
    join.require((status['label'], status['status'], status['exit_code']) == (FAILED_JOB, 'failed', 1)
                 and status['lease_released'] is True and status['all_children_exited'] is True,
                 'The exact earlier failed join did not release')
    return extent


def envelopes(archive, archive_extent):
    join.require((archive.start, archive.end - archive.start) == archive_extent
                 and archive.packs.get(join.fnv(join.OWNER)) == join.EXTENT,
                 'The one original stock fixed-symbol pack extent changed')
    archive.read_pack(join.OWNER, maximum_width=join.EXTENT[1])
    result = {}
    for path, key in join.KEYS.items():
        meta, payload = archive.member(join.OWNER, key, decode=False)
        join.require(payload is None, 'The metadata-only member lookup attempted to decode')
        if meta is None:
            result[path] = None
        else:
            join.require(meta['member_hash'] == f'{key:016x}' and meta['encoding'] in ('stored', 'oodle', 'unknown'),
                         'The exact bounded member envelope changed')
            result[path] = {field: meta[field] for field in ('encoded_bytes', 'decoded_size_declared', 'encoding')}
    join.require(set(archive.opened) == {join.OWNER} and archive.total_read == join.EXTENT[1],
                 'The metadata retry opened a different stock pack')
    return result


def probe():
    extent = admission()
    before = join.inventory.stamp(join.IMAGE)
    budget = join.inventory._Budget()
    budget.deadline = STARTED + join.TIME_LIMIT
    join.require(before[0] == join.inventory.ROMFS_SIZE and monotonic() < budget.deadline,
                 'The exact original source or one-second metadata deadline changed')
    with join.IMAGE.open('rb') as stream:
        result = envelopes(join.Archive(join.IMAGE, stream, budget), extent)
    join.require(join.inventory.stamp(join.IMAGE) == before and monotonic() < budget.deadline,
                 'The original source changed or the metadata retry exceeded its time bound')
    return {'kind': 'violet_compass_fixed_symbol_member_metadata', 'inventory_receipt_sha256': join.RECEIPT,
            'prior_failed_child_sha256': FAILED_LOG, 'prior_failed_status_sha256': FAILED_STATUS,
            'stock_owner_extent': list(join.EXTENT), 'stock_members': result,
            'decoded_members': 0, 'zip_opened': False}


def self_test():
    class Fixture:
        start, end = 80, 1_000_000
        packs = {join.fnv(join.OWNER): join.EXTENT}
        opened, total_read = {}, 0

        def read_pack(self, owner, *, maximum_width):
            assert (owner, maximum_width) == (join.OWNER, join.EXTENT[1])
            self.opened = {owner: True}
            self.total_read = maximum_width

        def member(self, owner, key, *, decode):
            assert owner == join.OWNER and decode is False
            return {'member_hash': f'{key:016x}', 'encoded_bytes': 50, 'decoded_size_declared': 100,
                    'encoding': 'oodle' if key == join.KEYS[join.REFLECTION] else 'unknown'}, None

    result = envelopes(Fixture(), (Fixture.start, Fixture.end - Fixture.start))
    assert result[join.REFLECTION] == {'encoded_bytes': 50, 'decoded_size_declared': 100, 'encoding': 'oodle'}
    assert result[join.DATA]['encoding'] == 'unknown'
    print('Both exact metadata lookups remain decode-disabled and preserve unknown encoding.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--check-inputs', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.probe:
        print(json.dumps(probe()), flush=True)
    elif args.check_inputs:
        admission()
        print(json.dumps({'prior_failed_child_sha256': FAILED_LOG, 'prior_failed_status_sha256': FAILED_STATUS}), flush=True)
    else:
        self_test()
