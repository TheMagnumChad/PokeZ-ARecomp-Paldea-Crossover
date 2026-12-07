"""Read the exact native handlers that run before the deferred clerk request."""

from bisect import bisect_right
import json
import sys

from verify_violet_academy_plus_consumer import cached_analyzer
from za_native_station_profile_diff import QA, read_profile
from za_station_transition_owner import admitted_path, check_unchanged, direct_call_sites, released_report


BASE = 0x7000000000
TARGETS = (0x36b3d8, 0x370108, 0x3703a0)


def windows(native, decode, lo, hi, width):
    end = min(lo + width, hi)
    rows = list(decode(native.image[lo:end], lo))
    if [at for at, _, _, _ in rows] != list(range(lo, end, 4)):
        raise ValueError('The exact native registration window did not decode')
    return rows


def ownership():
    prior = released_report('paldea-unified-za-clerk-registration-source-01',
                            'f18799b023cfb2337eb6505a929abeeb33a66027c15341a2e541b4f1ecca9113')
    caller, = prior['handlers']['0x370108']['live_profile_positive_direct_callers']
    code = {at: (op, args) for at, _, op, args in caller['body']}
    if code[0x36bf08] != ('add', 'x1, sp, #0x60') or code[0x36bf0c] != ('mov', 'x0, x20'):
        raise ValueError('The original registration ownership inputs changed')
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    extents = {lo: hi for lo, hi in native.eh_frame_ranges() if lo in TARGETS}
    body = {}
    for entry in TARGETS[1:]:
        end = extents[entry]
        if end - entry != prior['handlers'][hex(entry)]['bytes']:
            raise ValueError('The exact registration body changed')
        body[hex(entry)] = windows(native, decoder.disasm_lite, entry, end, end - entry)
    caller_inputs = windows(native, decoder.disasm_lite, 0x36be70, extents[TARGETS[0]], 0xc0)
    check_unchanged(path, stamp)
    print(json.dumps({'caller_inputs': caller_inputs, 'bodies': body, 'live_owner_proven': False}), flush=True)


def registry():
    prior = released_report('paldea-unified-za-clerk-registration-owner-01',
                            'f272039eb639447519af10620828a2e0f31b20b3a460506c0805a0336f0fd1f7')
    code = {at: (op, args) for at, _, op, args in prior['caller_inputs']}
    if code[0x36bee4] != ('add', 'x8, sp, #0x78') or code[0x36bee8] != ('bl', '#0xc4e60'):
        raise ValueError('The original receiver factory call changed')
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    targets = {0xc4e60, TARGETS[0]}
    extents = {lo: hi for lo, hi in native.eh_frame_ranges() if lo in targets}
    end = extents[0xc4e60]
    if not native.lo <= 0xc4e60 < end <= native.hi:
        raise ValueError('The registry borrow lies outside native text')
    getter = windows(native, decoder.disasm_lite, 0xc4e60, end, 0x210)
    after = windows(native, decoder.disasm_lite, 0x36bf28, extents[TARGETS[0]], 0x68)
    check_unchanged(path, stamp)
    print(json.dumps({'registry_borrow_bytes': end - 0xc4e60, 'registry_borrow_prefix': getter,
                      'caller_cleanup': after}), flush=True)


def registry_release():
    prior = released_report('paldea-unified-za-clerk-registry-borrow-02',
                            'd441cbf3b2795f3fe839c3cf3ee83e109c9ab8dabf2ee8d8e3921edf2551c4bc')
    getter = {at: (op, args) for at, _, op, args in prior['registry_borrow_prefix']}
    if getter[0xc4e74] != ('add', 'x9, x9, #0x880') or getter[0xc4ee8] != ('ccmp', 'x12, x10, #0, ne'):
        raise ValueError('The original registry handle validation changed')
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    extents = {lo: hi for lo, hi in native.eh_frame_ranges() if lo in (0x36b3d8, 0xc55e0)}
    end = extents[0x36b3d8]
    if end - 0x36b3d8 != 14480:
        raise ValueError('The exact registration parent changed')
    parent = windows(native, decoder.disasm_lite, 0x36b3d8, end, 14480)
    uses = [(index, row[0]) for index, row in enumerate(parent) if '[sp, #0x78]' in row[3]]
    if (0x36beec not in {at for _, at in uses} or 0x36bf28 not in {at for _, at in uses}):
        raise ValueError('The original registry wrapper operands changed')
    release_windows = {}
    for index, at in uses:
        clip = parent[max(0, index - 3):index + 15]
        if 0x36beec <= at <= 0x36c0f4 or any(op == 'ldaxrh' for _, _, op, _ in clip):
            release_windows[hex(at)] = clip
    if len(release_windows) > 48:
        raise ValueError('Too many distinct refcount windows')
    dependent = windows(native, decoder.disasm_lite, 0xc55e0, extents[0xc55e0], 0xb0)
    check_unchanged(path, stamp)
    print(json.dumps({'wrapper_use_count': len(uses), 'wrapper_release_windows': release_windows,
                      'dependent_prefix': dependent}), flush=True)


def main():
    profiles = [read_profile(QA / label, (4600, 6100), allow_entry_samples=True)
                for label in ('adieu-lobby-actor-hold-01', 'cl-bnd-w', 'ad-def-c2')]
    expected = ((0, 3, 3), (0, 1, 1), (0, 1, 1))
    if any(tuple(profile.get(BASE + target, 0) for profile in profiles) != count
           for target, count in zip(TARGETS, expected, strict=True)):
        raise ValueError('A retained registration profile changed')
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    spans = sorted(set(native.eh_frame_ranges()))
    starts = [start for start, _ in spans]
    result = {}
    for entry in TARGETS:
        start, end = spans[bisect_right(starts, entry) - 1]
        if entry != start or not 0 < end - start <= 0x4000:
            raise ValueError('The original registration extent changed')
        calls = []
        for site in direct_call_sites(native, entry):
            owner, limit = spans[bisect_right(starts, site) - 1]
            if owner <= site < limit and any(profile.get(BASE + owner, 0) for profile in profiles[1:]):
                calls.append({'owner': hex(owner), 'site': hex(site), 'counts': [p.get(BASE + owner, 0) for p in profiles],
                              'body': windows(native, decoder.disasm_lite, max(owner, site - 20), limit, 40)})
        slots = [hex(at) for at, kind, _, value in native.nso.relocs if kind == 1027 and value == entry]
        if len(calls) > 12 or len(slots) > 12:
            raise ValueError('The registration caller list exceeded its bound')
        result[hex(entry)] = {'bytes': end - start, 'prefix': windows(native, decoder.disasm_lite, start, end, 112),
                              'live_profile_positive_direct_callers': calls, 'relative_slots': slots}
    check_unchanged(path, stamp)
    print(json.dumps({'handlers': result, 'live_registration_ownership_proven': False}), flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['--ownership']:
        ownership()
    elif sys.argv[1:] == ['--registry']:
        registry()
    elif sys.argv[1:] == ['--release']:
        registry_release()
    else:
        main()
