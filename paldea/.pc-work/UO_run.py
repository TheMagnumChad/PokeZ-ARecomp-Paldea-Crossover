"""TR-UO-1: replay SJ's stock Hotel Z-A donut-counter route with the UO list trace (hidden, muted, private copy).

The plan names a fresh QA label and the SJ route file (SJ_hotel-donuts-a01.json: post-game lumiose-open-01 copy,
lobby entry, counter dialogue, list open, DOWN/UP/A/B). The route, seed and captures are reused unchanged; the
function profile switches to the UO pins and LARECOMP_UO_TRACE=1 enables the 12 observe-only hooks.

Usage: UO_run.py [--check] --host mh-NN UO_uo-donut-trace-a01.json   (the lead runs it; children use --check only)
"""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import MH_module_run as mh
import UO_build

HERE = Path(__file__).resolve().parent
PROFILE = ('UO_UI_OPEN', 'UO_DS_REQUEST_RUN', 'UO_DS_PAGE_NEW', 'UO_DS_ON_OPEN', 'UO_DS_COUNT', 'UO_DS_ROW_BIND',
           'UO_DS_CURSOR', 'UO_DS_DECIDE', 'UO_DS_CANCEL', 'UO_PAGE_CLOSE')


def control_for(plan):
    label = plan['label']
    mh.require(re.fullmatch(r'uo-[a-z0-9-]{1,29}', label) and not (mh.QA / label).exists(), 'Choose a fresh UO label')
    route = json.loads((HERE / plan['route']).read_text(encoding='utf-8-sig'))
    mh.require(route['label'] == 'sj-hotel-donuts-a01' and route['supplied_save_seed'] == 'lumiose-open-01',
               'UO reuses SJ_hotel-donuts-a01 (post-game lumiose-open-01 copy) unchanged')
    source = mh.QA / '_supplied-saves' / route['supplied_save_seed']
    mh.require((source / 'receipt.json').is_file() and (source / 'save/save_0/main').is_file(),
               'Private supplied save copy or receipt is missing')
    pins = UO_build.pins()
    entries = [f'{0x7000000000 + pins[name][0]:010x}' for name in PROFILE]
    control = {key: route[key] for key in ('supplied_save_seed', 'input', 'stop_frame', 'capture_frames')}
    control.update(label=label, function_profile={'frames': route['function_profile']['frames'], 'entries': entries})
    return control


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    cli.add_argument('--host', required=True, help='Closed MH host job that carries the uo-trace module')
    cli.add_argument('plan', type=Path)
    args = cli.parse_args()
    mh.require(re.fullmatch(r'mh-[0-9]+[a-z]{0,2}', args.host), 'Invalid MH host job')
    mh.HOST_JOB, mh.HOST_DIR = args.host, f'za-{args.host}'
    control = control_for(json.loads(args.plan.read_text(encoding='utf-8-sig')))
    UO_build.rules(UO_build.HOOK.read_bytes(), UO_build.HEADER.read_bytes())
    if args.check:
        print('UO trace control passed static checks:', control['label'], len(control['function_profile']['entries']),
              'profiled entries')
        return 0
    mh.require(mh.host_pin(), f'Build and release the uo-trace host {args.host} first')
    with TemporaryDirectory(prefix='uo-trace-', dir=mh.PRIVATE) as tmp:
        path = Path(tmp) / 'control.json'
        path.write_text(json.dumps(control), encoding='utf-8')
        result = mh.runner({UO_build.ENV: '1'})['main'](path)
    if result:
        return result
    out = mh.QA / control['label']
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
    mh.require('[uo] installed 1 mode=trace hooks=12/12' in log, 'UO trace did not install; see game.log')
    seen = sorted({m for m in re.findall(r'\[uo\] (\w+) n=', log)})
    print('UO kinds seen:', ' '.join(seen) or 'none')
    print('Compare with the SJ route captures (list_open 4770-4800). Fill the [T] items in UO_list_ui.md from the '
          '[uo] lines (tid, lr chain, ui_open name, row path, count, decide sel/state, close).')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
