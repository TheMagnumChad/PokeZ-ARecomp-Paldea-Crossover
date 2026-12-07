"""WJ r16 trace runner: run_unified_za_qa with WJ_trace_ctl under LAYERS key wj_trace_ingredient (W6C_t1_run's shape).
Usage: WJ_trace_run.py PLAN.json [--dry-check]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

if __name__ == '__main__':
    path = Path(sys.argv[1])
    plan = json.loads(path.read_bytes())
    if len(sys.argv) > 2 and sys.argv[2] == '--dry-check':
        import WJ_trace_ctl
        print(json.dumps(WJ_trace_ctl.dry_check(plan['wj_trace_ingredient'])))
        raise SystemExit(0)
    import run_unified_za_qa as qa
    qa.LAYERS['wj_trace_ingredient'] = 'WJ_trace_ctl'
    raise SystemExit(qa.main(path))
