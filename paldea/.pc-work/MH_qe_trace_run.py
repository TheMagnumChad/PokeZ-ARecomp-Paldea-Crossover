"""Replay the retained Flygon and stock Absol routes on the mh-40 Mega trace host."""
import json
import os
from pathlib import Path
import re
import sys
from unittest.mock import patch

import MH_module_run as mh
import NM_run as nm
import PV_run as pv
from QE_build import ENV

HOST = 'mh-40'
SPECIES = {'flygon': 330, 'absol': 359}


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('--check', '--run'):
        raise SystemExit(f'Usage: {Path(sys.argv[0]).name} (--check | --run) CONTROL.json')
    plan = json.loads(Path(sys.argv[2]).read_bytes())
    variant = plan['lh_variant']
    mh.require(plan['hidden'] is True and plan['muted'] is True, 'The Mega replays require hidden, muted QA')
    mh.require(os.environ.get(ENV) == '1', f'{ENV}=1 is required')
    replay = {'flygon': pv.main, 'absol': nm.main}[variant]
    qa = nm.nd.lh.w18.qa

    def trace_run(control):
        scope['LAYERS'].update(qa.LAYERS)
        return scope['main'](control)

    with patch.multiple(mh, HOST_JOB=HOST, HOST_DIR=f'za-{HOST}'):
        scope = mh.runner({ENV: '1'})
        with patch.object(qa, 'main', trace_run):
            status = replay()
    if status or sys.argv[1] == '--check':
        return status
    log = (mh.QA / plan['label'] / 'game.log').read_text(encoding='utf-8', errors='replace')
    mh.require('[qe] installed hooks=6/6' in log, 'QE did not install all six hooks')
    for event in ('load', 'swap'):
        mh.require(re.search(rf'\[qe\] {event} [^\r\n]*\bspecies={SPECIES[variant]}\b', log),
                   f'QE recorded no {event} for {variant}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
