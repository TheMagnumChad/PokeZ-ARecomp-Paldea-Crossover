"""Claude-lead slot queue: like claude_lead_slot.py, but takes the next spec from the first line of a queue file
each time (edit the file to reorder or insert between jobs). Lines starting with # are skipped; a line HOLD stops.
usage: claude_lead_queue.py <queue.txt>"""
import json
import sys
from pathlib import Path
import MB_common as MB
import claude_lead_slot as slot   # noqa: E402 (reuses quiet() and the runner call)

queue = Path(sys.argv[1])
import VW_lanes
while VW_lanes.ON:   # VW: two lane runners share one queue; pop under a file lock
    spec = VW_lanes.pop_line(queue)
    if spec is None:
        print('QUEUE EMPTY OR HOLD', flush=True); break
    if slot.run_one(spec) == 'stop':
        break
boot_failed = set()   # shortcut: in-memory, per queue runner; persist if runners get restarted mid-batch
while not VW_lanes.ON:
    lines = [l.strip() for l in queue.read_text().splitlines() if l.strip() and not l.strip().startswith('#')]
    if not lines or lines[0] == 'HOLD':
        print('QUEUE EMPTY OR HOLD', flush=True); break
    spec = lines[0]
    queue.write_text('\n'.join(lines[1:]) + '\n')
    try:   # a run whose boot check failed is not launched (VP 2026-12-03)
        sj = json.loads(Path(spec).read_text(encoding='utf-8-sig')); cmd = [str(c) for c in sj.get('command', [])]
    except Exception:
        sj, cmd = {}, []
    if sj.get('env', {}).get('VP_SHARED') in boot_failed:
        print('SKIP boot check failed', spec, flush=True); continue
    stop = slot.run_one(spec) == 'stop'
    if '--boot' in cmd:
        try:
            ok = json.loads((slot.RUNS / sj['label'] / 'profile.json').read_text(encoding='utf-8-sig')).get('status') == 'passed'
        except Exception:
            ok = False
        if not ok:
            boot_failed.add(cmd[cmd.index('--boot') + 1])
    try:   # user 2026-12-02: a finished run must not leave its game copy behind (logs, frames, save, receipts stay)
        label = json.loads(Path(spec).read_text(encoding='utf-8-sig'))['label']
        for sub in ('data/mods', 'data/cache', 'data/za/mods', 'data/za/cache'):
            MB.rm_tree(MB.QA + label + '/' + sub, True, lambda m: None)
        print('STRIPPED', label, flush=True)
    except Exception as e:
        print('STRIP FAILED', spec, e, flush=True)
    if stop:
        break
