"""VQ66/67: RF_open.py launcher with host switches, the WH memory lift and a test-host gate check (RF's files untouched).

1. Host switches: RF_open -> MH17_run -> MH_module_run.runner(env) passes only the trace module's own switch; this
   wrapper adds LARECOMP_CBUF_AT_SUBMIT / LARECOMP_LOG_CBUF_AT_SUBMIT / LARECOMP_RENDER_THREAD (0|1) from the spec env.
2. Memory lift: VQ_RF_LIFT = plus2g (default) | plus1g | fit800 | auto | off. Right before launch the runner calls
   BF_spec_lint.check_mounted_files(data); the wrapper first writes <data>/mods/wh-memory (WH_memory_profile.write:
   lifted trinity_config.trowc + app_memory_mb.txt, the player-install path the host reads when no env is set), then
   runs the original check, which so covers the added mod as well.
3. Gate check: MH_module_run.log_checks expects '[mh-gate] mh-17 merged host'; with VP_TEST_HOST=za-mh-NN set, the
   check runs against mh-NN (the host actually used) instead, so a correct test-host run is not marked failed.
Host = VP_TEST_HOST as usual. Same CLI as RF_open.py: <plan.json> [--dry-check].
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import BF_spec_lint  # noqa: E402
import MH_module_run  # noqa: E402

SWITCHES = ('LARECOMP_CBUF_AT_SUBMIT', 'LARECOMP_LOG_CBUF_AT_SUBMIT', 'LARECOMP_RENDER_THREAD')
STOCK_CONFIG = Path('D:/Games/Paldea/temp/wh/trinity_config.trowc')     # stock Z-A 2.0.2 trinity_config (checked)
LIFT = os.environ.get('VQ_RF_LIFT') or 'plus2g'
TEST_HOST = os.environ.get('VP_TEST_HOST')
_runner, _check, _log_checks = MH_module_run.runner, BF_spec_lint.check_mounted_files, MH_module_run.log_checks


def runner(env):
    extra = {k: os.environ[k] for k in SWITCHES if os.environ.get(k) in ('0', '1')}
    if extra:
        print(f'[VQ_rf_ref] host switches passed: {extra}', flush=True)
    return _runner({**env, **extra})


def check_mounted_files(data, *a, **k):
    if LIFT != 'off':
        import WH_memory_profile as WH
        host = MH_module_run.PRIVATE / (TEST_HOST or MH_module_run.HOST_DIR) / 'lasrecomp.exe'
        rec = WH.write(data, STOCK_CONFIG.read_bytes(), LIFT, WH.detect(host))
        print(f"[VQ_rf_ref] memory lift {rec['chosen']['tier']}: app {rec['chosen']['app_memory_mb']} MB, "
              f"heaps {rec['chosen']['heaps_mb']} -> {Path(data) / WH.MOD}", flush=True)
    return _check(data, *a, **k)


def log_checks(*a, **k):
    if not TEST_HOST:
        return _log_checks(*a, **k)
    saved = MH_module_run.HOST_JOB
    MH_module_run.HOST_JOB = TEST_HOST.removeprefix('za-')       # accept the gate line of the host actually used
    try:
        return _log_checks(*a, **k)
    finally:
        MH_module_run.HOST_JOB = saved


MH_module_run.runner, BF_spec_lint.check_mounted_files, MH_module_run.log_checks = runner, check_mounted_files, log_checks
import RF_open  # noqa: E402

if __name__ == '__main__':
    raise SystemExit(RF_open.main(sys.argv[1:]))
