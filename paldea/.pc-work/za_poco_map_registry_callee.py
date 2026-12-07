"""Project the exact withheld map callee and one witnessed predecessor's return."""

from argparse import ArgumentParser
import json

import za_poco_map_registry_handoff as handoff


first, flow = handoff.first, handoff.flow
CHILD = 'ee895a346ff7af94251aafc2228cebccb24c4200306df87de57a2f85c65a71d1'
RELEASE = '2d5f370713dd08b6b53c3790dfe9df8e9cf6e2db0138ab09c782b254c06a88c9'
PRIOR = ('paldea-unified-za-poco-map-registry-handoff-01', RELEASE, CHILD)
PREDECESSOR_SITE, PREDECESSOR = 0x183B94, 0x185D20
TARGET_END = handoff.TARGET + 660


def admission():
    row = handoff.closed(PRIOR)
    first.require(row['kind'] == 'za_map_shared_registry_scalar_and_call_projection'
                  and row['stock_main_sha256'] == first.STOCK_MAIN_SHA
                  and row['map_observer_host_receipt_sha256'] == handoff.HOST_RECEIPT
                  and row['taxi_child_sha256'] == handoff.TAXI[2]
                  and row['map_first_edges_child_sha256'] == flow.PRIOR_CHILD
                  and (row['call_site'], row['callee_entry']) == (hex(handoff.SITE), hex(handoff.TARGET))
                  and row['callee'] == {'status': 'withheld_target_outside_text_or_cap', 'extent_bytes': 660}
                  and row['registry_scalar_first_use']['role'] == 'overwritten_before_explicit_read'
                  and row['call_arguments']['x0'] == [{'kind': 'untyped_call_return_lane',
                      'direct_callee_offset': hex(PREDECESSOR), 'offset': hex(PREDECESSOR_SITE)}]
                  and row['native_geography_provider_proved'] is False, 'The exact released handoff changed.')


def inspect(native, decoder, arm):
    for site, target in ((handoff.SITE, handoff.TARGET), (PREDECESSOR_SITE, PREDECESSOR)):
        first.require(first.resolve_edge(native.word, (native.lo, native.hi), site, target)['form'] == 'direct_link',
                      'An observed direct link changed.')
    spans = native.eh_frame_ranges()
    ends = {hi for lo, hi in spans if lo == handoff.TARGET}
    first.require(0 < len(spans) <= first.MAX_EXTENTS and ends == {TARGET_END}
                  and native.lo <= handoff.TARGET < TARGET_END <= native.hi, 'The admitted exact 660-byte target changed.')
    regions = tuple((name, at, at + length) for name, (at, length) in
                    ((name, getattr(native.nso, name)) for name in ('rodata', 'data')))

    def project(start, end):
        words = (flow.projection_word(ins, arm) for ins in first.instructions(native, decoder, start, end))
        return flow.target_projection(list(words), start, regions) | {'extent_bytes': end - start}

    primary = project(handoff.TARGET, TARGET_END)
    handoff.deadline()
    previous = {'status': 'withheld_no_unique_bounded_predecessor_extent'}
    ends = {hi for lo, hi in spans if lo == PREDECESSOR}
    if len(ends) == 1:
        end, = ends
        if native.lo <= PREDECESSOR < end <= min(handoff.TARGET, native.hi) and end - PREDECESSOR <= 660:
            try:
                detail = project(PREDECESSOR, end)
            except ValueError:
                previous = {'status': 'withheld_predecessor_return_unresolved', 'extent_bytes': end - PREDECESSOR}
            else:
                keys = ('status', 'extent_bytes', 'normal_return_count', 'normal_return_x0_states',
                        'reachable_open_control_count', 'x0_return_type_proved')
                previous = {key: detail[key] for key in keys}
    return {'callee': primary, 'predecessor_return': previous}


def probe():
    admission()
    handoff.deadline()
    path = first.staged_main_path()
    before = path.stat()
    first.require(first.digest(path) == first.STOCK_MAIN_SHA, 'The exact stock native module changed.')
    module, decoder, arm, _ = first.cached_analyzer()
    data = inspect(module('main', path, 0, 'c'), decoder, arm)
    after = path.stat()
    first.require((before.st_size, before.st_mtime_ns, before.st_ino) == (after.st_size, after.st_mtime_ns, after.st_ino),
                  'The exact stock native module changed during observation.')
    handoff.deadline()
    print(json.dumps({'kind': 'za_map_exact_bounded_registry_callee_projection', 'prior_child_sha256': CHILD,
                      'stock_main_sha256': first.STOCK_MAIN_SHA, 'callee_entry': hex(handoff.TARGET),
                      'predecessor_entry': hex(PREDECESSOR), **data,
                      'native_geography_provider_proved': False, 'raw_code_or_payload_emitted': False},
                     allow_nan=False), flush=True)


def self_test():
    from struct import pack_into, unpack_from
    from types import SimpleNamespace

    admission()
    _, decoder, arm, _ = first.cached_analyzer()
    image = bytearray(TARGET_END)
    for site, target in ((handoff.SITE, handoff.TARGET), (PREDECESSOR_SITE, PREDECESSOR)):
        pack_into('<I', image, site, 0x94000000 | ((target - site) // 4))
    for addr in range(handoff.TARGET, TARGET_END, 4):
        pack_into('<I', image, addr, 0xD503201F)
    for addr in (handoff.TARGET, PREDECESSOR):
        pack_into('<II', image, addr, 0xAA0103E0, 0xD65F03C0)
    extents = [(handoff.TARGET, TARGET_END), (PREDECESSOR, PREDECESSOR + 8)]
    native = SimpleNamespace(lo=PREDECESSOR_SITE, hi=TARGET_END, image=image,
                             nso=SimpleNamespace(rodata=(0, 0), data=(0, 0)),
                             eh_frame_ranges=lambda: extents, word=lambda addr: unpack_from('<I', image, addr)[0])
    result = inspect(native, decoder, arm)
    assert result['callee']['extent_bytes'] == 660 and result['callee']['normal_return_count'] == 1
    assert result['predecessor_return']['normal_return_count'] == 1
    extents.append((PREDECESSOR, PREDECESSOR + 12))
    assert inspect(native, decoder, arm)['predecessor_return']['status'] == 'withheld_no_unique_bounded_predecessor_extent'
    print('Exact closed admission, 660-byte callee and conditional predecessor return passed in memory.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    if cli.parse_args().self_test:
        self_test()
    else:
        probe()
