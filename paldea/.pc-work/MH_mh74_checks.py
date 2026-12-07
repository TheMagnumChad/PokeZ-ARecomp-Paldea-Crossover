"""Stock smokes and one VP shared-build boot for mh-74 (MH_mh73_checks.py shape; sealed runners).

mh-74 only adds default-off logs/switches (VY v2, XP cbuf-at-submit), so the checks prove it is INERT by default:
stock smokes = mh-70's (stock app memory, no override lines) + no [zerocbuf]/[shortcbuf] line and the mh-73 gate line;
the boot = VP boot of the same td2-ek5-yng-face overlay mh-70's wi5 boots used, on VP_TEST_HOST=za-mh-73, again with
no [zerocbuf]/[shortcbuf] line (the switches cannot reach the game through this runner: run_unified_za_qa drops
inherited LARECOMP_* variables; turning them on is the Nemona spec's job through VH's host_switches allowlist).
"""
from argparse import ArgumentParser
import json
import os
import re

import MH_mh74_zc2 as zc
import MH_smoke as smoke
import TB_lumiose_regress as tb

av = smoke.av
LOGS = ('[zerocbuf]', '[shortcbuf]', '[cbuf2]', '[xfbage]', '[cas]')


def inert(log):
    av.require(not any(x in log for x in LOGS), 'mh-74 logged a uniform-buffer/xfb line with its switches off')


def stock(mode, lumiose, build_run):
    for name in ('APP_MEMORY_MB', 'WH_HEAP_TRACE', 'VSYNC_NS', 'W17_DEX_VIEWS', 'FS_INDEX', 'LOG_ZERO_CBUF',
                 'LOG_SHORT_CBUF', 'VK_CBUF_FULL', 'LOG_CBUF_FROM', 'LOG_XFB_AGE', 'CBUF_AT_SUBMIT',
                 'LOG_CBUF_AT_SUBMIT'):
        av.require(f'LARECOMP_{name}' not in os.environ, f'Stock run requires LARECOMP_{name} unset')
    labels = ({'play': 'mh-lp-74a', 'continue': 'mh-lc-74a'} if lumiose else {'play': 'mh-p-74a', 'continue': 'mh-c-74a'})
    pin = smoke.host_pin(zc.LABEL, build_run)
    cases = smoke.cases(pin, zc.LABEL, labels, build_run)
    if lumiose:
        cases = tb.build_cases(cases, zc.LABEL, labels)
    _, stamp = smoke.stamp_of(cases)
    if mode == 'check':
        for label in labels.values():
            av.require(not (av.QA / label).exists() and not (av.PRIVATE / 'runs' / label).exists(), f'{label} in use')
        print(json.dumps({'static_check': 'passed', 'labels': labels, 'build_run': build_run}))
        return 0
    av.require(pin is not None, f'Build and release {zc.LABEL} before running smoke')
    code = av.native_run(cases, mode, stamp)
    if code:
        return code
    label = labels[mode]
    result = smoke.log_checks(label, zc.LABEL)
    log = (av.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    memory = re.findall(r'^\[kernel\] reported application memory: (0x[0-9a-f]+) bytes$', log, re.M)
    av.require(memory and all(int(v, 16) == 0xcd500000 for v in memory)
               and '[wh-heap]' not in log and '[vi] vsync period ' not in log, 'Stock host ran with an override')
    inert(log)
    result.update(build=zc.LABEL, leg=mode, label=label, stack_stamp=stamp, reported_app_memory_bytes=int(memory[0], 16))
    if lumiose:
        result['route_sha256'] = tb.route_sha(cases)
        (av.PRIVATE / 'runs' / label / 'TB_result.json').write_text(json.dumps(result), encoding='utf-8')
    print(json.dumps(result))
    return 0


def boot(name, label, build_run):
    from VP_convert import QA, boot as vp_boot

    av.require(os.environ.get('VP_TEST_HOST') == f'za-{zc.LABEL}', 'Boot check requires the pinned mh-74 host')
    av.check_release(build_run)
    code = vp_boot(name, label)
    if code:
        return code
    log = (QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    av.require(f'[mh-gate] {zc.LABEL} merged host' in log, 'Boot did not run the mh-74 host')
    inert(log)
    print(json.dumps({'label': label, 'host': zc.LABEL, 'cbuf_logs': 'off as expected'}))
    return 0


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    kind = parser.add_mutually_exclusive_group(required=True)
    kind.add_argument('--smoke', choices=('check', 'play', 'continue'))
    kind.add_argument('--boot', nargs=2, metavar=('OVERLAY', 'LABEL'))
    parser.add_argument('--lumiose', action='store_true')
    parser.add_argument('--build-run', required=True)
    args = parser.parse_args()
    raise SystemExit(boot(*args.boot, args.build_run) if args.boot else stock(args.smoke, args.lumiose, args.build_run))
