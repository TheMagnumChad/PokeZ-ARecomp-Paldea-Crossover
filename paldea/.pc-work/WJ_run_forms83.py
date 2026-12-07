"""WJ r26: Mosslax proof runner (wj-forms-02) = WJ_run_forms.py (imported unchanged: B-04 forms bank via wj-forms-text-02,
habitat time-06, seed wj-dex-seen-05) + the dex form-count module (WJ_form_count.c, LARECOMP_WJ_FORM_COUNT=1, first
carried by host mh-83). Without it Snorlax's form count is 1 and Mosslax's page is never listed (WJ_r9_notes.md).
Log check: gate reports 3 switches (dex views, habitat, form count) and the w17-dex, ct-habitat and
"[wj-form-count] installed 1" lines.
r28: habitat wj-habitat-time-09 (owner's final rules), forms bank B-06 via wj-forms-text-02.
Usage: WJ_run_forms83.py <plan.json> [check]
"""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_run_forms as f  # noqa: E402

h = f.h
h.BIN_STAGE = h.BANK_STAGE = 'wj-habitat-time-09'     # r28 default: no paradox habitat; Mosslax/Decorator + rarity line
FC_ENV, FC_INSTALLED = 'LARECOMP_WJ_FORM_COUNT', '[wj-form-count] installed 1 '
_env_of = h.WJ_run.env_of


def env_of(plan):
    h.require(plan.get('wj_form_count') is True, 'WJ_run_forms83 needs "wj_form_count": true')
    return {**_env_of(plan), FC_ENV: '1'}


def log_checks(module, env, prefix, label, *, install_prefix=None):
    import MH_module_run as mh
    log = (mh.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    gate = re.findall(r'\[mh-gate\] mh-[\w.]+ merged host, (\d+) module switches set', log)
    h.require(gate and all(n == '3' for n in gate), f'gate: {gate}')
    keys = (h.WJ_run.VIEWS_ENV, h.HAB_ENV, FC_ENV)
    for key in keys:
        h.require(f'[mh-gate] module switch {key}={env[key]}' in log, f'gate did not log {key}')
    lines = log.splitlines()
    heads = (install_prefix or f'{prefix} installed 1 ', h.HAB_INSTALLED, FC_INSTALLED)
    got = [l for l in lines if l.startswith(heads)]
    h.require(all(any(l.startswith(x) for l in got) for x in heads), f'missing install line among {heads}')
    return {'gate_switches': list(keys), 'installed': got[:4]}


h.WJ_run.env_of = env_of

if __name__ == '__main__':
    import MH_module_run
    MH_module_run.log_checks = log_checks
    if sys.argv[2:] == ['check']:
        h.WJ_run.check(sys.argv[1])
    else:
        p, = sys.argv[1:]
        raise SystemExit(h.WJ_run.run(p))
