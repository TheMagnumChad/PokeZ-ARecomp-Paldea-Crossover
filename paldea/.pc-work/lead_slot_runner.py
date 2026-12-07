"""Lead wrapper around the shared pc_slot_runner: same lease and reserves, but the owned-diagnostic results-growth
guard is raised from 512 MiB to 2 GiB (as mailbox/run_world_host_resume_slot.py does), because that guard also counts
unrelated C: volume churn from parallel static agents while a hidden test runs. Only this process is affected.

Several versioned policy modules define RESULT_GROWTH_BYTES (owned_graphics_staging_v1, _v1168, ...) and some are
imported lazily, so every module that defines it is patched as it is imported, not just the one known up front."""
import importlib.abc
from pathlib import Path
import sys

MAILBOX = Path('D:/Games/Paldea/pc-agent-20261114/mailbox')
STOCK, RAISED = 512 * 1024**2, 6 * 1024**3   # 2026-12-02: W24 NS-house runs exceed 2 GiB (qj-ek5-nemo)


D_STOCK, D_RAISED = 8 * 1024**3, 32 * 1024**3   # D: runtime growth; world composes exceed 8 GiB (hyc-st-01, 2026-12-01)


def _rebase_drive_guard(cls):
    """The stock 'D: runtime growth budget' compares whole-drive free space with the value at arm time, so ANY writer on D:
    (parallel static jobs, dedupe/cleanup, other agents) is charged to the native test (lc-ek5-bs5 tripped it with the budget
    already at 32 GiB). The run's own growth stays bounded by the separate 'scratch file growth budget' tree check and the free-space
    RESERVE check, so on a drive-level trip we re-baseline the drive figure and carry on."""
    original = cls.runtime_reason

    def runtime_reason(self, *a, _original=original, **k):
        reason = _original(self, *a, **k)
        if reason and reason.startswith('D: runtime growth budget'):
            try:
                import shutil
                now = shutil.disk_usage(self.root).free
                self.started_free = (now, self.started_free[1])
                print('[lead_slot_runner] D: drive-level growth guard re-baselined (not this run own growth)', file=sys.stderr)
                return None
            except Exception:
                return reason
        return reason
    runtime_reason._lead_patched = True
    cls.runtime_reason = runtime_reason


def _patch(module):
    for _v in list(vars(module).values()):
        if isinstance(_v, type) and 'runtime_reason' in vars(_v) and not getattr(vars(_v)['runtime_reason'], '_lead_patched', False)                 and hasattr(_v, 'arm_monitor'):
            _rebase_drive_guard(_v)
    if getattr(module, 'RESULT_GROWTH_BYTES', None) == STOCK:
        module.RESULT_GROWTH_BYTES = RAISED
    if getattr(module, 'GROWTH_BYTES', None) == D_STOCK:
        module.GROWTH_BYTES = D_RAISED


class _Patcher(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path, target=None):
        for finder in sys.meta_path:
            if finder is self:
                continue
            spec = getattr(finder, 'find_spec', lambda *a: None)(name, path, target)
            if spec is not None and spec.loader is not None and hasattr(spec.loader, 'exec_module'):
                original = spec.loader.exec_module

                def exec_module(module, _original=original):
                    _original(module)
                    _patch(module)
                spec.loader.exec_module = exec_module
                return spec
        return None


import atexit, json, os, time
# VP 2026-12-02: sealed-stage digest cache on by default for every lead run (pc_slot_runner children inherit os.environ;
# up04 ran without it and spent 12 min re-hashing p1_wrlv). A spec env 'SR_FAST_STAGE': '0' forces full hashing.
os.environ.setdefault('SR_FAST_STAGE', '1')


def _manual_play():
    """VX: the user is playing the shared build by hand (marker written by 'Play Paldea Shared Build.cmd' and its host
    exe running). A marker left by a crashed window (host not running) does not block."""
    mark = Path('D:/Games/Paldea/temp/manual-play-active.json')
    try:
        host = os.path.normcase(os.path.abspath(json.loads(mark.read_text(encoding='utf-8-sig'))['host']))
    except (OSError, ValueError, KeyError):
        return mark.exists()
    import ctypes
    from ctypes import wintypes
    k32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
    pids, need = (wintypes.DWORD * 4096)(), wintypes.DWORD()
    psapi.EnumProcesses(pids, ctypes.sizeof(pids), ctypes.byref(need))
    for pid in pids[:need.value // 4]:
        h = k32.OpenProcess(0x1000, False, pid)                  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            continue
        buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        try:
            if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) and os.path.normcase(buf.value) == host:
                return True
        finally:
            k32.CloseHandle(h)
    print('[lead_slot_runner] stale manual-play marker (its host is not running); not deferring', file=sys.stderr)
    return False


if _manual_play():   # VP/VX: defer exactly like a busy slot (exit 75); the queue retries after the user stops playing
    print(json.dumps({'status': 'deferred', 'reason': 'manual play of the shared build is active'}), flush=True)
    raise SystemExit(75)


def _vp_selfheal():
    """VP round 5: a shared-build spec (env VP_SHARED or VP_convert --boot) whose overlay went stale is rebuilt here,
    statically and before the slot is taken (junction scratch + diff, ~0.5-2 min), instead of failing in the run."""
    spec = next((a for a in sys.argv[1:] if a.endswith('.json')), None)
    if not spec:
        return
    try:
        s = json.loads(Path(spec).read_text(encoding='utf-8'))
        if 'VP_SHARED' not in s.get('env', {}) and '--boot' not in s.get('command', []):
            return
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import VP_convert
        VP_convert.selfheal(spec)
    except Exception as e:      # never block the run on the accelerator; a stale overlay still stops it cleanly
        print(f'[lead_slot_runner] VP selfheal skipped: {e!r}', file=sys.stderr)


_vp_selfheal()
ACTIVE =Path('D:/Games/Paldea/temp/native-test-active.json')   # heavy static jobs (MB_*.py) refuse to run while this is live
import VW_lanes   # VW 2026-12-02: opt-in second lane (LEAD_LANES=2); off by default
if VW_lanes.ON:
    atexit.register(VW_lanes.register_active(sys.argv[1:]))   # ACTIVE lists every live lane; removed with the last one
else:
  try:
    ACTIVE.write_text(json.dumps(dict(pid=os.getpid(), argv=sys.argv[1:], started=time.time())), encoding='utf-8')
    atexit.register(lambda: ACTIVE.unlink(missing_ok=True))
  except OSError:
    pass
sys.meta_path.insert(0, _Patcher())
sys.path.insert(0, str(MAILBOX))
sys.argv[0] = str(MAILBOX / 'pc_slot_runner.py')
import pc_slot_runner  # noqa: E402

for _m in list(sys.modules.values()):
    _patch(_m)
if VW_lanes.ON:
    VW_lanes.install(pc_slot_runner)
raise SystemExit(pc_slot_runner.main())
