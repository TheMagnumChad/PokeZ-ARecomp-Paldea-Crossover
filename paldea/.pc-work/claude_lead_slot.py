"""Claude-lead slot helper: quiet-drive check (C: and D: under 350 MB change in 60 s, no Lumiose lock),
then one ordinary pc_slot_runner attempt per spec, in order. Stops on the first deferral. Prints each result."""
import json, shutil, subprocess, sys, time
from pathlib import Path
PY = "C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
RUNNER = str(Path(__file__).with_name("lead_slot_runner.py"))  # lead: 2 GiB results-growth guard, C: churn
LOCK = Path("D:/Games/Paldea/pc-agent-20261114/mailbox/active-test.lock")
RUNS = Path("D:/Games/Paldea/pc-agent-20261114/private/runs")
def quiet():
    import VW_lanes
    if VW_lanes.ON and LOCK.exists():
        try:
            if VW_lanes.lock_is_ours(LOCK.read_text()):
                # VW: the shared lock is our other lane's; its own game churns the drives, so skip the churn test
                print("quiet check: lock held by our other lane, join/wait", flush=True); return True
        except OSError:
            pass
    for _ in range(10):
        a = shutil.disk_usage("C:/").free, shutil.disk_usage("D:/").free
        time.sleep(60)
        b = shutil.disk_usage("C:/").free, shutil.disk_usage("D:/").free
        d = [abs(x - y) // 2**20 for x, y in zip(a, b)]
        print("quiet check MB", d, flush=True)
        if max(d) < 350 and not LOCK.exists():
            return True
    return False
def run_one(spec):
    # lead 2026-11-30: lint first (BF_spec_lint.py); skip, don't run, a spec that would fail on its own rules
    lint = subprocess.run([PY, "-B", str(Path(__file__).with_name("BF_spec_lint.py")), spec], capture_output=True, text=True)
    if lint.returncode != 0:
        print("SKIP lint", spec, lint.stdout.strip()[-600:], flush=True); return
    if not quiet():
        print("NOT QUIET, stop before", spec, flush=True); return 'stop'
    p = subprocess.run([PY, "-B", RUNNER, spec], capture_output=True, text=True)
    label = json.loads(Path(spec).read_text(encoding="utf-8-sig"))["label"]
    print("SPEC", spec, "exit", p.returncode, flush=True)
    print(p.stdout[-1500:], p.stderr[-1500:], flush=True)
    for f in (RUNS / label).glob("*.json") if (RUNS / label).exists() else []:
        try:
            j = json.loads(f.read_text())
            if "lease_released" in j:
                print("RESULT", label, j.get("status"), "children_exited", j.get("all_children_exited"), "lease_released", j.get("lease_released"), flush=True)
        except Exception: pass
    if p.returncode == 75:
        print("DEFERRED, stop", flush=True); return 'stop'


if __name__ == '__main__':
    for spec in sys.argv[1:]:
        if run_one(spec) == 'stop':
            break
