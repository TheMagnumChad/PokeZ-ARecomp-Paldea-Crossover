"""Stock smoke and VP cold/warm checks for mh-70, using sealed runners."""
from argparse import ArgumentParser
import json
import os
import re

import MH_mh70_xm as xm
import MH_smoke as smoke
import TB_lumiose_regress as tb

av = smoke.av


def metrics(log):
    scans = re.findall(r'^\[fs\] new-file scan: (\d+) files from (\d+) layers in (\d+) ms \(layer de-dup (\d+) ms\)$', log, re.M)
    frames = re.findall(r'^\[wg\] first frame: (\d+) ms from host start$', log, re.M)
    av.require(scans and len(frames) == 1, 'Missing scan, dedup, or first-frame timings')
    return {'scans': [list(map(int, scan)) for scan in scans], 'first_frame_ms': int(frames[0])}


def stock(mode, lumiose, build_run):
    for name in ('APP_MEMORY_MB', 'WH_HEAP_TRACE', 'VSYNC_NS', 'W17_DEX_VIEWS', 'FS_INDEX'):
        av.require(f'LARECOMP_{name}' not in os.environ, f'Stock run requires LARECOMP_{name} unset')
    labels = ({'play': 'mh-lp-70', 'continue': 'mh-lc-70'} if lumiose
              else {'play': 'mh-p-71', 'continue': 'mh-c-71'})
    pin = smoke.host_pin(xm.LABEL, build_run)
    cases = smoke.cases(pin, xm.LABEL, labels, build_run)
    if lumiose:
        cases = tb.build_cases(cases, xm.LABEL, labels)
    _, stamp = smoke.stamp_of(cases)
    if mode == 'check':
        for label in labels.values():
            av.require(not (av.QA / label).exists() and not (av.PRIVATE / 'runs' / label).exists(), f'{label} in use')
        print(json.dumps({'static_check': 'passed', 'labels': labels, 'build_run': build_run}))
        return 0
    av.require(pin is not None, f'Build and release {xm.LABEL} before running smoke')
    code = av.native_run(cases, mode, stamp)
    if code:
        return code
    label = labels[mode]
    result = smoke.log_checks(label, xm.LABEL)
    log = (av.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    memory = re.findall(r'^\[kernel\] reported application memory: (0x[0-9a-f]+) bytes$', log, re.M)
    av.require(memory and all(int(value, 16) == 0xcd500000 for value in memory)
               and '[wh-heap]' not in log and '[vi] vsync period ' not in log, 'Stock host ran with an override')
    result.update(build=xm.LABEL, leg=mode, label=label, stack_stamp=stamp,
                  reported_app_memory_bytes=int(memory[0], 16), **metrics(log))
    if lumiose:
        result['route_sha256'] = tb.route_sha(cases)
        (av.PRIVATE / 'runs' / label / 'TB_result.json').write_text(json.dumps(result), encoding='utf-8')
    print(json.dumps(result))
    return 0


def boot(name, label, build_run, after):
    from VP_convert import QA, boot as vp_boot

    av.require(os.environ.get('VP_TEST_HOST') == f'za-{xm.LABEL}', 'Boot check requires the pinned mh-70 host')
    av.check_release(build_run)
    if after:
        av.check_release(after)
        av.require(any(xm.CACHE.glob('*.idx')), 'Warm boot requires indexes from the released cold boot')
    else:
        av.require(not xm.CACHE.exists(), 'Cold boot requires a fresh index directory')
    code = vp_boot(name, label)
    if code:
        return code
    log = (QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    info = metrics(log)
    built = re.findall(r'^\[fs\] layer index built: (.+) \(\d+ files\)$', log, re.M)
    hits = re.findall(r'^\[fs\] layer index hit: (.+) \(\d+ files\)$', log, re.M)
    av.require('[fs] test-overlay inventory: live' in log
               and all('test-overlay' not in layer.lower() for layer in built + hits), 'Test overlay must be live')
    if after:
        av.require(hits and not built, 'Warm boot did not reuse all eligible indexes')
        cold = metrics((QA / after / 'game.log').read_text(encoding='utf-8', errors='replace'))
        av.require([row[:2] for row in cold['scans']] == [row[:2] for row in info['scans']],
                   'Cold and warm layer/file counts differ')
    else:
        av.require(built, 'Cold boot did not build any eligible indexes')
    print(json.dumps({'label': label, 'index_builds': len(built), 'index_hits': len(hits), **info}))
    return 0


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    kind = parser.add_mutually_exclusive_group(required=True)
    kind.add_argument('--smoke', choices=('check', 'play', 'continue'))
    kind.add_argument('--boot', nargs=2, metavar=('OVERLAY', 'LABEL'))
    parser.add_argument('--lumiose', action='store_true')
    parser.add_argument('--build-run', required=True)
    parser.add_argument('--after')
    args = parser.parse_args()
    raise SystemExit(boot(*args.boot, args.build_run, args.after) if args.boot
                     else stock(args.smoke, args.lumiose, args.build_run))
