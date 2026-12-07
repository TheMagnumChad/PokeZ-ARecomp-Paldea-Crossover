"""XW: the Paldea install with independent steps at the same time. W21_install.py stays the default and is not changed:
this runs W21's own argument parsing, input resolution, step plan, fingerprints, resume, slot rule, output checks,
receipts and handoff, and replaces only cmd_install's one-after-another loop with a scheduler.
  XW_install_parallel.py install [W21 options...] [--xw-jobs N] [--xw-dry]
  XW_install_parallel.py check                          static: graph, output-overlap and undeclared-read report
  --xw-plan XW_firstplay_steps.json   region-first: only the plan's steps, with its per-step argv/env/depends
                                      overrides; their receipts are marked partial so the full install rebuilds them
                                      (the generators' own parts make that cheap) and the handoff publishes only what
                                      exists (steps not built yet are inactive for it, as opt-in steps are today).
  --xw-background                     the remainder (XW_install_background.md): runs while lasrecomp.exe is closed
                                      (below-normal priority, all CPUs) and pauses while it runs; XW_BG_WHILE_PLAYING=1
                                      instead keeps going at idle priority on a quarter of the CPUs, 2 steps at once,
                                      world parts one at a time. Publishing waits until the game is closed.
Graph: each step's "depends" list (109 of 110 steps declare one; ay-validate is the root). Outputs are declared on 107
steps; inputs ("sources") on only 16, so reads of other steps' outputs are trusted to "depends" and audited by `check`
(a build script that names another step's output folder without depending on it, directly or through others).
Scheduling: a step starts when every step it depends on (that runs in this install) has finished and verified. Job
limit: logical CPUs; memory: each running step reserves 4 GB (Blender or slot steps) or 1.5 GB (others) of the RAM
free at start minus 4 GB. A failure stops new starts, lets running steps finish, and returns 1 (resume picks up).
The w4-world step gets W4_PART_JOBS (XW_w4_parts.patch), w4t-terrain and w4v-layers W4_TILE_JOBS (XW_tile_jobs.patch):
half the logical CPUs, at most (RAM budget - 4) / 4 GB; each reserves 4 GB per parallel child. Ignored without them.
Same bytes for any job count: every step runs exactly the commands the serial runner runs (--xw-dry prints them; the
list is computed from the plan and inputs only, never from timing), each step's inputs are complete before it starts,
and `check` proves no two unordered steps write the same output path. The world tiles were checked separately
(101 existing parts: 535 paths written by more than one tile, all with identical bytes).
"""
import ctypes
import json
import os
from pathlib import Path
import re
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W21_install as W  # noqa: E402


def free_ram_gb():
    class MS(ctypes.Structure):
        _fields_ = [('len', ctypes.c_ulong), ('load', ctypes.c_ulong), ('total', ctypes.c_ulonglong),
                    ('avail', ctypes.c_ulonglong), ('pt', ctypes.c_ulonglong), ('pa', ctypes.c_ulonglong),
                    ('vt', ctypes.c_ulonglong), ('va', ctypes.c_ulonglong), ('ve', ctypes.c_ulonglong)]
    m = MS()
    m.len = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.avail / 2 ** 30


FAN = {'w4-world': 'W4_PART_JOBS', 'w4t-terrain': 'W4_TILE_JOBS', 'w4v-layers': 'W4_TILE_JOBS'}  # (child fan-out env)


def weight(step, fan=1):
    """RAM reserved: 4 GB a Blender/slot process (run_watched's per-child cap), 1.5 GB a light one; a fan-out step
    reserves one 4 GB child per parallel part."""
    return 4.0 * fan if step['id'] in FAN else 4.0 if step.get('slot') or 'blender' in step.get('tools', ()) else 1.5


def closure(steps, sid, key):
    seen, todo = set(), [sid]
    while todo:
        for d in key(todo.pop()):
            if d not in seen:
                seen.add(d)
                todo.append(d)
    return seen


def scripts_of(step):
    out = set()
    for spec in (step.get('build'),):
        for argv in (spec if spec and isinstance(spec[0], list) else [spec] if spec else []):
            out |= {a for a in argv if isinstance(a, str) and a.endswith('.py')}
    return {n for n in out if (HERE / n).is_file()}  # (the step's own scripts: shared registries name every stage)


def check(steps):
    """Static audit: unordered steps writing overlapping outputs; build scripts naming an unordered step's output."""
    ids = list(steps)
    up = {s: closure(steps, s, lambda x: steps[x]['depends']) for s in ids}
    ordered = lambda a, b: a in up[b] or b in up[a]
    outs = {s: [o['path'] for o in steps[s].get('outputs', [])] for s in ids}
    overlap, reads = [], []
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if ordered(a, b):
                continue
            for pa in outs[a]:
                for pb in outs[b]:
                    if pa == pb or pa.startswith(pb.rstrip('/') + '/') or pb.startswith(pa.rstrip('/') + '/'):
                        overlap.append((a, b, pa, pb))
    audit_ok = [r[:2] for r in (json.loads(OVERLAY.read_text(encoding='utf-8')).get('audit_ok', [])
                                 if OVERLAY.is_file() else [])]  # (reader, writer, why): a mode the install never runs
    texts = {s: ''.join((HERE / n).read_text(encoding='utf-8', errors='replace') for n in scripts_of(steps[s]))
             for s in ids}
    for a in ids:
        for b in ids:
            if a == b or b in up[a] or a in up[b]:
                continue
            for p in outs[b]:
                tail = '/'.join(p.replace('{ws}', '').split('/')[-2:])
                if '{' not in tail and len(tail) > 8 and tail in texts[a] and [a, b] not in audit_ok:
                    reads.append((a, b, tail))
    return {'steps': len(ids), 'with_depends': sum(1 for s in ids if steps[s]['depends']),
            'with_outputs': sum(1 for s in ids if steps[s].get('outputs')),
            'with_sources': sum(1 for s in ids if steps[s].get('sources')),
            'unordered_output_overlaps': overlap, 'possible_undeclared_reads': reads}


def parallel_install(args, steps, order, inp, runner=None):
    runner = runner or W.run_build
    progress = W.Progress(args.progress_file, quiet=args.json)
    lock = threading.Lock()
    emit = lambda **e: (lock.acquire(), progress.emit(**e), lock.release())
    only = set(args.only.split(',')) if args.only else None
    if inp.private.resolve() != W.PRIVATE.resolve() and not args.relocatable:
        raise SystemExit('The generators still write below the fixed private root (XH_root.patch).')
    table, prints = W.statuses(steps, order, inp)
    plan = json.loads(Path(XW_PLAN).read_text(encoding='utf-8'))['steps'] if XW_PLAN else {}
    for sid, o in plan.items():  # (region-first overrides; the plan's fingerprint never matches a full build)
        steps[sid] = {**steps[sid], **({'build': o['build']} if 'build' in o else {}),
                      'depends': [d for d in steps[sid]['depends'] if d not in o.get('drop_depends', ())]}
        if sid in prints:
            prints[sid] = f'{prints[sid]}|xw-plan'
    work = [sid for sid in order if table[sid][0] != 'skipped' and (not only or sid in only) and (not plan or sid in plan)]
    visible = {s: (dict(steps[s], opt_in_env='XW_NOT_BUILT_YET') if plan and s not in plan else steps[s]) for s in steps}
    jobs = XW_JOBS or os.cpu_count() or 1
    ram = max(4.0, free_ram_gb() - 4.0)
    part_jobs = str(max(1, min((os.cpu_count() or 2) // 2, int((ram - 4) // 4))))
    if XW_DRY:
        level = {}
        for sid in work:
            level[sid] = 1 + max([level[d] for d in steps[sid]['depends'] if d in level] or [0])
            step = steps[sid]
            cmds = [] if step.get('builtin') else W.commands(step['build'], inp, step)
            print(json.dumps({'step': sid, 'wave': level[sid], 'weight_gb': weight(step, int(part_jobs)),
                              'commands': cmds, 'env': {**W.step_env(step), **plan.get(sid, {}).get('env', {}),
                                                        **({FAN[sid]: part_jobs} if sid in FAN else {})}}))
        print(json.dumps({'steps': len(work), 'waves': max(level.values() or [0]), 'jobs': jobs, 'ram_gb': round(ram, 1)}))
        return 0
    emit(event='start', steps=len(work), edition=inp.edition, profile=inp.profile, partial=inp.partial,
         notices=inp.notices, jobs=jobs)
    pending, running, done, failed = list(work), {}, set(), []
    used = [0.0]
    cv = threading.Condition()

    def run_step(sid):
        step, ok = steps[sid], False
        try:
            outs = W.outputs(step, inp)
            if args.resume and table[sid][0] == 'current' and all(W.verify_output(o)['ok'] for o in outs):
                emit(event='skip', step=sid, reason='current')
                ok = True
                return
            if step.get('slot') and not args.lead_slot and inp.private.resolve() == W.PRIVATE.resolve():
                emit(event='blocked', step=sid, reason='heavy step needs the native slot here; rerun with --lead-slot')
                return
            emit(event='step', step=sid, title=step['title'])
            started = time.time()
            if step.get('builtin') == 'validate':
                pass
            elif step.get('builtin') == 'handoff':
                W.handoff(visible, order, inp, progress)
            else:
                extra = {**W.step_env(step), **plan.get(sid, {}).get('env', {})}
                if XW_PLAN or XW_BG:  # (play-first: a running game may mount these outputs; XW_atomic/sitecustomize.py)
                    extra.update(XW_ATOMIC='1', PYTHONPATH=os.pathsep.join(
                        filter(None, [str(HERE / 'XW_atomic'), os.environ.get('PYTHONPATH')])))
                if sid in FAN:
                    extra[FAN[sid]] = '1' if XW_BG and game_running() else part_jobs
                for argv in W.commands(step['build'], inp, step):
                    code, log = runner(argv, inp, step_vars=extra)
                    if code != 0:
                        emit(event='failed', step=sid, argv=argv, code=code, log=log[-2000:])
                        return
            checked = [W.verify_output(o) for o in outs]
            if not all(c['ok'] for c in checked):
                emit(event='failed', step=sid, reason='stage verification', stage=checked)
                return
            W.write_receipt(inp, sid, {'step': sid, 'fingerprint': prints[sid],
                                       'finished': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                                       'seconds': round(time.time() - started, 1), 'outputs': checked,
                                       'inputs': inp.fingerprint()})
            emit(event='done', step=sid, seconds=round(time.time() - started, 1))
            ok = True
        except Exception as error:  # (reported like a failed command; the scheduler stops starting new steps)
            emit(event='failed', step=sid, reason=f'{type(error).__name__}: {error}'[:500])
        finally:
            with cv:
                used[0] -= weight(steps[sid], int(part_jobs))
                del running[sid]
                (done.add(sid) if ok else failed.append(sid))
                cv.notify_all()

    with cv:
        while pending or running:
            ready = [s for s in pending if all(d in done or d not in work for d in steps[s]['depends'])]
            started_one = False
            if XW_BG:
                jobs = background(cpus=os.cpu_count() or 4)
                if jobs == 0:  # (game running, while-playing mode off: wait for it to close)
                    cv.wait(30)
                    continue
            for sid in ready:
                if failed or len(running) >= jobs:
                    break
                if running and used[0] + weight(steps[sid], int(part_jobs)) > ram:
                    continue  # (a lighter ready step behind it may still fit: no head-of-line blocking)
                pending.remove(sid)
                used[0] += weight(steps[sid], int(part_jobs))
                running[sid] = threading.Thread(target=run_step, args=(sid,), daemon=True)
                running[sid].start()
                started_one = True
            if failed and not running:
                break
            if not started_one:
                if not running and pending:
                    emit(event='failed', reason='no runnable step (dependency failed or blocked)', left=pending[:20])
                    return 1
                cv.wait()
    if failed:
        return 1
    if XW_BG and game_running():  # (never re-publish under a running game: the launcher's next Play does it)
        emit(event='publish-deferred', reason='lasrecomp.exe running; W21_install.py runtime-handoff before next Play')
    elif not inp.fixture and only is None:  # (as cmd_install: after every step)
        from W21_runtime import handoff as publish_handoff
        emit(event='published', seal=publish_handoff(inp, visible))
    emit(event='finished', fraction=1.0)
    return 0


XW_JOBS, XW_DRY, XW_PLAN, XW_BG = 0, False, None, False


def game_running():
    import subprocess
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq lasrecomp.exe', '/NH'], capture_output=True, text=True).stdout
    return 'lasrecomp.exe' in out.lower()


def background(cpus):
    """Priority and CPUs for the NEXT steps started (children inherit both); returns the job limit."""
    k = ctypes.windll.kernel32
    me = k.GetCurrentProcess()
    if game_running():
        if os.environ.get('XW_BG_WHILE_PLAYING') != '1':
            return 0
        k.SetPriorityClass(me, 0x40)                                        # IDLE_PRIORITY_CLASS
        k.SetProcessAffinityMask(me, ((1 << max(2, cpus // 4)) - 1) << (cpus - max(2, cpus // 4)))  # top quarter
        return 2
    k.SetPriorityClass(me, 0x4000)                                          # BELOW_NORMAL_PRIORITY_CLASS
    k.SetProcessAffinityMask(me, (1 << cpus) - 1)
    return XW_JOBS or cpus
OVERLAY = HERE / 'XW_steps_overlay.json'


def with_overlay(load):
    """W21's load_steps plus XW_steps_overlay.json: extra depends (found by `check`), steps a player never needs."""
    def wrapped(*a, **k):
        meta, steps = load(*a, **k)
        ov = json.loads(OVERLAY.read_text(encoding='utf-8')) if OVERLAY.is_file() else {}
        for sid, extra in ov.get('add_depends', {}).items():
            steps[sid]['depends'] = [*steps[sid]['depends'], *[d for d in extra if d not in steps[sid]['depends']]]
        for sid, step in ov.get('add_steps', {}).items():  # (XW) new steps, e.g. owned-copy adapters
            steps[sid] = dict(step, id=sid)
        for sid, fields in ov.get('set_fields', {}).items():
            steps[sid] = {k: v for k, v in {**steps[sid], **fields}.items() if v is not None or k == 'check'}
        for sid in ov.get('skip_player', {}):
            steps[sid]['opt_in_env'] = 'XW_BUILD_' + sid.upper().replace('-', '_')  # (W21 skips it unless set)
        return meta, steps
    return wrapped


def main(argv):
    global XW_JOBS, XW_DRY, XW_PLAN, XW_BG
    if argv[:1] == ['check']:
        _, steps = (W.load_steps if '--raw' in argv else with_overlay(W.load_steps))()
        print(json.dumps(check(steps), indent=1))
        return 0
    if '--xw-jobs' in argv:
        i = argv.index('--xw-jobs')
        XW_JOBS = int(argv[i + 1])
        del argv[i:i + 2]
    if '--xw-plan' in argv:
        i = argv.index('--xw-plan')
        XW_PLAN = argv[i + 1]
        del argv[i:i + 2]
    if '--xw-background' in argv:
        XW_BG = True
        argv.remove('--xw-background')
    if '--xw-dry' in argv:
        XW_DRY = True
        argv.remove('--xw-dry')
    W.cmd_install = parallel_install  # (W21's main looks the command up at call time)
    W.load_steps = with_overlay(W.load_steps)
    return W.main(argv)


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
