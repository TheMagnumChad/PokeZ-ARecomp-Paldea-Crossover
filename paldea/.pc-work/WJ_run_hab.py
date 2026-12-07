"""WJ r20: WJ_run.py plus the Pokédex habitat page (MH module ct-habitat on the host, switch LARECOMP_W17_HABITAT=1)
with the WJ habitat data mounted in the test overlay. A new file so the queued wj-dex-08 (WJ_run.py) is untouched.

Plan = a WJ_run plan + "wj_habitat": true. Mounted on top of WJ_overlay's files:
  wj-habitat-time-02  romfs/world/exl/pokedex_sp_distribution_data/... .bin  (map pins per -03 alias)
  wj-habitat-time-04  romfs/ik_message/dat/<lang>/common/pokedex             (habitat lines, edition names fixed)
The -04 pokedex bank is a superset of w17-dex-order-01's (same text on every shared label, pokedex_30_06 included);
static() asserts that for all 11 languages, so mounting it over the order bank loses nothing.
Allowlist: ct-habitat is an mh-75 module whose envs are ('LARECOMP_W17_HABITAT',) (MH_build.modules_for), so the key
is accepted. Log check: gate reports 2 switches, both switch lines, the w17-dex and ct-habitat install lines.
Usage: WJ_run_hab.py <plan.json> [check]
"""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_run  # noqa: E402
import WJ_overlay  # noqa: E402
from W17_msg import Msg  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
HAB_ENV = 'LARECOMP_W17_HABITAT'
BIN_STAGE, BANK_STAGE = 'wj-habitat-time-02', 'wj-habitat-time-04'
HAB_INSTALLED = '[ct-habitat] installed 1 '
require = WJ_run.require


def hab_files():
    out = {}
    for stage, keep in ((BIN_STAGE, lambda r: r.endswith('.bin')), (BANK_STAGE, lambda r: True)):
        files = json.loads((PRIVATE / stage / 'manifest.json').read_text(encoding='utf-8'))['files']
        for rel, digest in files.items():
            if rel.startswith('romfs/') and keep(rel):
                out[rel[len('romfs/'):]] = (PRIVATE / stage / rel, digest)
    require(sum(k.endswith('.bin') for k in out) == 1 and sum(k.endswith('pokedex.dat') for k in out) == 11,
            'habitat files: 1 distribution bin + 11 pokedex banks')
    return out


def superset(base):
    """every pokedex label the order layer mounts keeps its text under the -04 bank."""
    for logical, (src, _) in base.items():
        if logical.endswith('/common/pokedex.dat'):
            hab = PRIVATE / BANK_STAGE / 'romfs' / logical
            o = Msg(src.read_bytes(), src.with_suffix('.tbl').read_bytes())
            h = Msg(hab.read_bytes(), hab.with_suffix('.tbl').read_bytes())
            require(all(l in h.index and h.text(l) == o.text(l) for l in o.labels), f'-04 bank drops order text: {logical}')


_files, _env_of = WJ_overlay.files, WJ_run.env_of


def files(value):
    base = _files(value)
    superset(base)
    return {**base, **hab_files()}


def env_of(plan):
    require(plan.get('wj_habitat') is True, 'WJ_run_hab needs "wj_habitat": true')
    return {**_env_of(plan), HAB_ENV: '1'}


def log_checks(module, env, prefix, label, *, install_prefix=None):
    import MH_module_run as mh
    log = (mh.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    gate = re.findall(r'\[mh-gate\] mh-[\w.]+ merged host, (\d+) module switches set', log)
    require(gate and all(n == '2' for n in gate), f'gate: {gate}')
    for key in (WJ_run.VIEWS_ENV, HAB_ENV):
        require(f'[mh-gate] module switch {key}={env[key]}' in log, f'gate did not log {key}')
    lines = log.splitlines()
    heads = (install_prefix or f'{prefix} installed 1 ', HAB_INSTALLED)
    got = [l for l in lines if l.startswith(heads)]
    require(all(any(l.startswith(h) for l in got) for h in heads), f'missing install line among {heads}')
    return {'gate_switches': [WJ_run.VIEWS_ENV, HAB_ENV], 'installed': got[:3],
            'ct_habitat': [l for l in lines if l.startswith('[ct-habitat] ')][:6]}


WJ_overlay.files, WJ_run.env_of = files, env_of


if __name__ == '__main__':
    import MH_module_run
    MH_module_run.log_checks = log_checks
    if sys.argv[2:] == ['check']:
        WJ_run.check(sys.argv[1])
    else:
        p, = sys.argv[1:]
        raise SystemExit(WJ_run.run(p))
