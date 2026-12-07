"""XW: self-check of XW_install_parallel.py and XW_w4_parts.patch (static; starts no generator).
1. W4_streamed_world.py + XW_w4_parts.patch: unique anchors, exact strip, parses, compiles.
2. The real plan with XW_steps_overlay.json: no unordered output overlaps, no undeclared reads (the runner's audit).
3. The scheduler on a synthetic 7-step graph with a fake generator runner: every step starts only after its depends
   finished, steps really overlap with jobs > 1, the commands run are the same set for 1 and 4 jobs, and a failure
   stops new starts and returns 1.
  XW_install_parallel_check.py
"""
import ast
import json
import threading
import time
import types

import XW_hfr_check as H
import XW_install_parallel as X

W = X.W


def patch_check():
    unit = 'W4_streamed_world.py'
    H.COMPOSED = (*H.COMPOSED, unit)
    edits = H.read_edits((H.HERE / 'XW_w4_parts.patch').read_bytes())[unit]
    raw = H.M.lf((H.HERE / unit).read_bytes())
    cooked = H.apply(raw, edits)
    assert H.apply(cooked, edits, reverse=True) == raw, 'no exact strip'
    ast.parse(cooked.decode('utf-8'))
    compile(cooked, unit, 'exec')
    return {'base_sha256': H.M.h(raw), 'hunks': len(edits)}


def scheduler_check(jobs, fail=None):
    graph = {'a': [], 'b': ['a'], 'c': ['a'], 'd': ['a'], 'e': ['b', 'c'], 'f': ['d'], 'g': ['e', 'f']}
    steps = {k: {'id': k, 'title': k, 'depends': v, 'build': [f'{k}.py'], 'tools': ['python']} for k, v in graph.items()}
    order = list(graph)
    log, finished, active, peak = [], set(), [0], [0]
    lock = threading.Lock()

    def runner(argv, inp, step_vars=None):
        sid = argv[0][:-3]
        with lock:
            assert all(d in finished for d in graph[sid]), f'{sid} started before its depends'
            active[0] += 1
            peak[0] = max(peak[0], active[0])
            log.append(tuple(argv))
        time.sleep(0.2)
        with lock:
            active[0] -= 1
            finished.add(sid)
        return (1, 'boom') if sid == fail else (0, '')

    saved = {k: getattr(W, k) for k in ('statuses', 'outputs', 'verify_output', 'write_receipt', 'Progress',
                                         'commands', 'step_env')}
    W.statuses = lambda s, o, i: ({k: ('missing', '') for k in s}, {k: 'fp' for k in s})
    W.outputs = lambda s, i: []
    W.write_receipt = lambda *a: None
    W.Progress = lambda path, quiet: types.SimpleNamespace(emit=lambda **e: None)
    W.commands = lambda spec, i, s: [spec]
    W.step_env = lambda s: {}
    X.XW_JOBS, X.XW_DRY = jobs, False
    X.free_ram_gb = lambda: 32.0  # (the test's own RAM: today's free memory must not decide it)
    args = types.SimpleNamespace(progress_file=None, json=True, only=None, relocatable=True, resume=False, lead_slot=True)
    inp = types.SimpleNamespace(private=W.PRIVATE, fixture=True, edition='violet', profile='stock', partial=False,
                                notices=[], fingerprint=lambda: {})
    try:
        rc = X.parallel_install(args, steps, order, inp, runner=runner)
    finally:
        for k, v in saved.items():
            setattr(W, k, v)
    return rc, sorted(log), peak[0]


def main():
    out = {'w4_parts_patch': patch_check()}
    _, steps = X.with_overlay(W.load_steps)()
    audit = X.check(steps)
    assert not audit['unordered_output_overlaps'] and not audit['possible_undeclared_reads'], audit
    out['plan_audit'] = {k: v for k, v in audit.items() if not isinstance(v, list)}
    rc1, log1, peak1 = scheduler_check(1)
    rc4, log4, peak4 = scheduler_check(4)
    assert rc1 == rc4 == 0 and log1 == log4 and peak1 == 1 and peak4 >= 3, (rc1, rc4, peak1, peak4)
    rcf, logf, _ = scheduler_check(4, fail='b')
    assert rcf == 1 and ('g.py',) not in logf and ('e.py',) not in logf, logf
    out['scheduler'] = {'same_commands_1_vs_4_jobs': True, 'max_parallel_4_jobs': peak4, 'failure_stops': True}
    print(json.dumps({'self_check': 'ok', **out}, indent=1))


if __name__ == '__main__':
    main()
