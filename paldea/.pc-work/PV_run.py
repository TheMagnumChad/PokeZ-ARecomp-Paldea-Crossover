"""TASK PV: NM_run (Wild Zone 1 Mega replay) with the w18-pv-stage-01 Mega Flygon variant applied after the W18/NF mount.

Same control schema, route and checks as NM_run.py (the control keeps layer `w18_custom_ingredient_ar` and label
`lh-fly-mega-nm-NN`); the only difference is that NF's mount is wrapped with PV_mount.apply (patched poke_model_param,
Mega appeal animation trio). Usage: PV_run.py (--check | --run) CONTROL.json. --check also verifies the PV stage hashes.
"""
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import NM_run as nm  # noqa: E402
import PV_mount as pv  # noqa: E402

nf = nm.nd.lh.nf


def check_stage():
    report = json.loads((pv.STAGE / 'pv-report.json').read_text(encoding='utf-8'))
    mp = report['model_param']
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731
    ok = sha(pv.STAGE / 'mod' / 'romfs' / mp['rel']) == mp['sha256'] and all(
        sha(pv.STAGE / 'megaappeal' / n) == r['sha256'] for n, r in report['megaappeal'].items())
    if not ok:
        raise SystemExit('PV stage hashes changed')
    print('PV stage ok: ' + mp['changed'])


def main():
    check_stage()
    original = nf.mount

    def mount(value, data):
        state = original(value, data)
        state['pv'] = pv.apply(data)
        return state
    with patch.object(nf, 'mount', mount):
        return nm.main()


if __name__ == '__main__':
    raise SystemExit(main())
