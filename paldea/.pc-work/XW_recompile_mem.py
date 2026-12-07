"""XW: the player's recompile (lasrecomp.exe --build-game, stock policy, existing passed host) with its peak memory and
CPU measured, for the first-play estimator's 8-thread case (XW_EST_RECOMPILE_GB is a guess today). Slot job through
the queue (it compiles; never beside another native job). No game launch.
Runs XW_build_timing.py's own build (same inputs, env and output layout, into private/build-time-stock-mem/) with its
subprocess.run swapped for one that samples the build's process tree once a second (Toolhelp snapshot; per process
working set, private commit, CPU time) and the machine's available RAM. Adds to timing.json and prints:
  peak_tree_working_set_gb, peak_tree_commit_gb, mean/peak_threads_busy (tree CPU seconds per wall second, 5 s
  windows), min_available_gb, logical_cpus, and the series (t, ws, commit, busy) every 5 s.
  XW_recompile_mem.py --host za-mh-75 [--check]
"""
import ctypes
import ctypes.wintypes as w
import os
import subprocess
import sys
import threading
import time

import XW_build_timing as T

k32, psapi = ctypes.WinDLL('kernel32', use_last_error=True), ctypes.WinDLL('psapi')


class PE(ctypes.Structure):
    _fields_ = [('dwSize', w.DWORD), ('cntUsage', w.DWORD), ('th32ProcessID', w.DWORD),
                ('th32DefaultHeapID', ctypes.c_size_t), ('th32ModuleID', w.DWORD), ('cntThreads', w.DWORD),
                ('th32ParentProcessID', w.DWORD), ('pcPriClassBase', ctypes.c_long), ('dwFlags', w.DWORD),
                ('szExeFile', ctypes.c_wchar * 260)]


class PMC(ctypes.Structure):
    _fields_ = [('cb', w.DWORD), ('PageFaultCount', w.DWORD)] + [(n, ctypes.c_size_t) for n in (
        'PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage',
        'QuotaPeakNonPagedPoolUsage', 'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage', 'PrivateUsage')]


class MS(ctypes.Structure):
    _fields_ = [('dwLength', w.DWORD), ('dwMemoryLoad', w.DWORD)] + [(n, ctypes.c_ulonglong) for n in (
        'ullTotalPhys', 'ullAvailPhys', 'ullTotalPageFile', 'ullAvailPageFile', 'ullTotalVirtual', 'ullAvailVirtual',
        'ullAvailExtendedVirtual')]


k32.CreateToolhelp32Snapshot.restype = w.HANDLE
k32.OpenProcess.restype = w.HANDLE


def tree(root):
    snap = k32.CreateToolhelp32Snapshot(2, 0)
    pe, kids = PE(), {}
    pe.dwSize = ctypes.sizeof(PE)
    ok = k32.Process32FirstW(snap, ctypes.byref(pe))
    while ok:
        kids.setdefault(pe.th32ParentProcessID, []).append(pe.th32ProcessID)
        ok = k32.Process32NextW(snap, ctypes.byref(pe))
    k32.CloseHandle(snap)
    out, todo = [], [root]
    while todo:
        p = todo.pop()
        out.append(p)
        todo += [c for c in kids.get(p, ()) if c != p]
    return out


def sample(pid):
    """(working set, private commit, CPU seconds) of one process; zeros when it is gone."""
    h = k32.OpenProcess(0x1000 | 0x0010, False, pid)   # QUERY_LIMITED_INFORMATION | VM_READ
    if not h:
        return 0, 0, None
    pmc = PMC()
    pmc.cb = ctypes.sizeof(PMC)
    psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb)
    c, e, kt, ut = (w.FILETIME() for _ in range(4))
    k32.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(kt), ctypes.byref(ut))
    k32.CloseHandle(h)
    ft = lambda f: (f.dwHighDateTime << 32 | f.dwLowDateTime) / 1e7
    return pmc.WorkingSetSize, pmc.PrivateUsage, ft(kt) + ft(ut)


def available():
    ms = MS()
    ms.dwLength = ctypes.sizeof(MS)
    k32.GlobalMemoryStatusEx(ctypes.byref(ms))
    return ms.ullAvailPhys


STATS = {}


def measured_run(cmd, **kw):
    child = subprocess.Popen(cmd, **{k: v for k, v in kw.items() if k != 'timeout'})
    cpu, series, peak, t0 = {}, [], {'ws': 0, 'commit': 0, 'avail_min': available()}, time.monotonic()
    done = threading.Event()

    def loop():
        last_t, last_cpu = t0, 0.0
        while not done.wait(1.0):
            ws = commit = 0
            for p in tree(child.pid):
                a, b, c = sample(p)
                ws, commit = ws + a, commit + b
                if c is not None:
                    cpu[p] = c                                   # (exited children keep their last CPU time)
            peak.update(ws=max(peak['ws'], ws), commit=max(peak['commit'], commit),
                        avail_min=min(peak['avail_min'], available()))
            now, total = time.monotonic(), sum(cpu.values())
            if now - last_t >= 5:
                series.append([round(now - t0), round(ws / 2**30, 2), round(commit / 2**30, 2),
                               round((total - last_cpu) / (now - last_t), 2)])
                last_t, last_cpu = now, total
    th = threading.Thread(target=loop, daemon=True)
    th.start()
    try:
        rc = child.wait(timeout=kw.get('timeout'))
    finally:
        done.set()
        th.join()
    busy = [s[3] for s in series] or [0]
    STATS.update(peak_tree_working_set_gb=round(peak['ws'] / 2**30, 2),
                 peak_tree_commit_gb=round(peak['commit'] / 2**30, 2),
                 mean_threads_busy=round(sum(cpu.values()) / max(1e-9, time.monotonic() - t0), 2),
                 peak_threads_busy=max(busy), min_available_gb=round(peak['avail_min'] / 2**30, 2),
                 logical_cpus=os.cpu_count(), tree_cpu_s=round(sum(cpu.values())), series_5s=series)
    return subprocess.CompletedProcess(cmd, rc)


if __name__ == '__main__':
    T.ENV['stock-mem'] = {}                                     # stock policy, own output folder
    T.subprocess = type('S', (), {'run': staticmethod(measured_run), 'STDOUT': subprocess.STDOUT,
                                   'CREATE_NO_WINDOW': subprocess.CREATE_NO_WINDOW})
    argv = [a for a in sys.argv[1:]] + ['--policy', 'stock-mem']
    if '--check' in argv:
        argv.remove('--check')
        argv.append('--check')
    rc = T.main(argv)
    if STATS:
        import json
        out = T.G.P / 'private' / 'build-time-stock-mem' / 'timing.json'
        doc = json.loads(out.read_text(encoding='utf-8'))
        doc['memory_cpu'] = STATS
        out.write_text(json.dumps(doc, indent=1), encoding='utf-8')
        print(json.dumps({k: v for k, v in STATS.items() if k != 'series_5s'}))
    raise SystemExit(rc)
