"""XW: the first-play wait, timed step by step on a FRESH private folder (never the player's data root, saves, settings or
install). Not queued; run it under the ordinary slot (it builds the game library: native compile load).
  XW_firstplay_timing.py --sequence today|new --host za-mh-NN [--boot-from QA_LABEL] [--keep] [--check]
today: exefs copy, then lasrecomp --build-game as crossover.py runs it (the host's own job count), no layer index.
new:   the same copy, then the build with the patched generator (--jobs, --bounds: zabounds-*.txt copied beside the
       host exe; needs a --host label carrying XW_gamebuild_fast + XW_gamebuild_tier + XW_gen_jobs patches) at the player
       job rule minus the 2 cores `prepare` leaves to the install (LARECOMP_GAMEBUILD_RESERVE=2, XW_prepare.patch), then
       the layer indexes written for the six layers of the 278,731-file QA mount (XW_layer_index.py, read-only on them).
Steps it does NOT run, and why (written into the result):
- Paldea install: W21_install.py writes below the fixed private root (D:/Games/Paldea/pc-agent-20261114/private) unless
  the W21 relocation migration exists, and its heavy steps need the native slot; so no fresh-folder run is possible.
  The result carries the plan's own estimate (W21_steps.json est_seconds) instead.
- Shader preparation: the host has no --prepare-shaders yet (XG).
- First boot to first frame: launching goes only through the shared hidden runner (run_unified_za_qa.py: private
  desktop, private save copy, scripted input, muted). --boot-from reads that run's game.log ("[fs] new-file scan",
  "[wg] first frame"). For "new", pass a QA run on a label carrying XW_layer_index.patch with LARECOMP_FS_INDEX_KEYS.
Disk: creates D:/Games/Paldea/temp/xw-firstplay/<sequence>-<stamp>/ (host exe copy ~60 MB, exefs ~110 MB, the build's
objects and library ~1-3 GB, fs-index/ ~25 MB); reads the game files from the private staging inputs only. The result
goes to D:/Games/Paldea/temp/xw/firstplay-<sequence>-<stamp>.json, outside that folder; the folder is deleted at the end
(also on failure) unless --keep. Nothing else is written.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

import XW_build_giant_o1 as G
import XW_layer_index as LI

FRESH = Path('D:/Games/Paldea/temp/xw-firstplay')
RESULTS = Path('D:/Games/Paldea/temp/xw')
BOUNDS = Path('D:/Games/Paldea/temp/xw/bounds')
STORE = Path('D:/Games/Paldea/shared-build/store')


def opts(argv):
    flags = {a for a in argv if a in ('--keep', '--check')}
    rest = [a for a in argv if a not in flags]
    return dict(zip(rest[::2], rest[1::2])), flags


def boot_numbers(label):
    log = (G.P / 'private/unified-za-qa' / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    scan = re.search(r'\[fs\] new-file scan: (\d+) files from (\d+) layers in (\d+) ms', log)
    hits = len(re.findall(r'\[fs\] layer index hit', log))
    first = re.search(r'\[wg\] first frame: (\d+) ms from host start', log)
    return {'qa_label': label, 'layer_files': scan and int(scan[1]), 'layers': scan and int(scan[2]),
            'layer_scan_ms': scan and int(scan[3]), 'index_hits': hits, 'first_frame_ms': first and int(first[1])}


def install_estimate():
    steps = json.loads((Path(__file__).with_name('W21_steps.json')).read_text(encoding='utf-8'))
    steps = steps['steps'] if isinstance(steps, dict) and 'steps' in steps else steps
    rows = steps.values() if isinstance(steps, dict) else steps
    return {'not_run': 'W21 writes below the fixed private root and its heavy steps need the slot',
            'plan_est_seconds': sum(s.get('est_seconds', 0) for s in rows),
            'plan_est_seconds_slot_steps': sum(s.get('est_seconds', 0) for s in rows if s.get('slot'))}


def qa_layers():
    """The six layers of the QA mount the 51 s scan was measured on, resolved in the shared-build store (read-only)."""
    names = ('test-overlay', 'academy-area-registry', 'ek5', 'violet-station-assets', 'w12-sv-pokemon',
             'w16-overworld-behavior')
    found = {}
    for n in names:
        hits = sorted(STORE.glob(f'{n}@*/romfs'), key=lambda p: p.stat().st_mtime)
        if hits:
            found[n] = hits[-1]
    return found


def main(argv):
    o, flags = opts(argv)
    seq, label = o['--sequence'], o['--host']
    assert seq in ('today', 'new'), seq
    hd = G.P / 'private' / label
    rec = json.loads((hd / 'receipt.json').read_text(encoding='utf-8'))
    exe, implib = hd / 'lasrecomp.exe', hd / 'lasrecomp.dll.a'
    assert rec.get('passed') is True and G.digest(exe) == rec['host_sha256'], f'{label}: no passed build'
    stamp = time.strftime('%Y%m%d-%H%M%S')
    out = FRESH / f'{seq}-{stamp}'
    settings = json.loads((G.REPO / 'crossover.local.json').read_text(encoding='utf-8-sig'))
    real_root = Path(settings['data_root']).resolve()
    assert not out.exists() and not out.resolve().is_relative_to(real_root) and not real_root.is_relative_to(FRESH)
    if seq == 'new':
        assert all((BOUNDS / f'zabounds-{m}.txt').is_file() for m in ('main', 'sdk')), 'run XW_bounds.py first'
    if '--check' in flags:
        print('check ok:', seq, label, '->', out, '| boot from', o.get('--boot-from', '-'))
        return 0
    result = {'sequence': seq, 'host': label, 'fresh_folder': str(out), 'steps': {}}
    try:
        app, game = out / 'host', out / 'data/extracted'
        app.mkdir(parents=True)
        shutil.copyfile(exe, app / exe.name)
        shutil.copyfile(implib, app / implib.name)
        if seq == 'new':
            for m in ('main', 'sdk'):
                shutil.copyfile(BOUNDS / f'zabounds-{m}.txt', app / f'zabounds-{m}.txt')
        t = time.time()
        (game / 'exefs').mkdir(parents=True)
        for m in G.MODULES:
            shutil.copyfile(G.DATA / 'za/exefs' / m, game / 'exefs' / m)
        result['steps']['copy_exefs_s'] = round(time.time() - t, 2)
        ucrt = Path(settings['za_ucrt']) / 'bin'
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(
            ('LARECOMP_', 'LUMIOSE_', 'LP_', 'TOTK_', 'GIT_CONFIG_', 'PYTHONPATH', 'PYTHONHOME'))}
        env.update(PATH=str(ucrt) + os.pathsep + env.get('PATH', ''), PYTHONPATH=settings['za_python_packages'],
                   PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', PYTHONNOUSERSITE='1',
                   GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0', GIT_CONFIG_COUNT='1',
                   GIT_CONFIG_KEY_0='protocol.allow', GIT_CONFIG_VALUE_0='never',
                   LARECOMP_DATA_ROOT=str(out / 'data'), LARECOMP_NO_UPDATE_CHECK='1', LARECOMP_NO_LAUNCHER='1',
                   LARECOMP_CC=str(ucrt / 'clang.exe'), LARECOMP_GEN=sys.executable,
                   LARECOMP_GEN_SCRIPT=str(G.REPO / 'tools/gen.py'), LARECOMP_GAMEBUILD_BACKGROUND='0')
        if seq == 'new':
            env.update(LARECOMP_GAMEBUILD_RESERVE='2', LARECOMP_GAMEBUILD_TIER='1')
        t = time.time()
        with (out / 'build.log').open('wb') as log:
            child = subprocess.run([str(app / exe.name), '--build-game', str(game)], cwd=G.REPO, env=env, stdout=log,
                                   stderr=subprocess.STDOUT, timeout=3500, creationflags=subprocess.CREATE_NO_WINDOW)
        result['steps']['build_s'] = round(time.time() - t, 1)
        result['steps']['build_exit'] = child.returncode
        launcher = (out / 'data/logs/launcher.log')
        lines = launcher.read_text(encoding='utf-8', errors='replace').splitlines() if launcher.exists() else []
        result['builder_lines'] = [l for l in lines if '[gamebuild]' in l and any(
            w in l for w in ('generated', 'generator', 'done in', 'jobs', 'tier', 'link', 'took', 'reused'))][:40]
        tsv = game / '.gamebuild/compile-times.tsv'
        rows = [l.split('\t') for l in tsv.read_text(encoding='utf-8').splitlines()] if tsv.exists() else []
        result['compile'] = {'objects': len(rows), 'cpu_s': round(sum(float(r[2]) for r in rows)),
                             'slowest': sorted(([float(r[2]), r[0]] for r in rows), reverse=True)[:5]}
        if seq == 'new':
            t, counts = time.time(), {}
            for name, romfs in qa_layers().items():  # (index written into the fresh folder; the layers are only read)
                files = LI.walk(romfs, LI.acp())
                (out / 'fs-index').mkdir(exist_ok=True)
                (out / 'fs-index' / f'{name}.idx').write_bytes(LI.encode('receipt:' + '0' * 64, files or []))
                counts[name] = len(files or [])
            result['steps']['layer_index_s'] = round(time.time() - t, 2)
            result['layer_index_files'] = counts
        result['steps']['paldea_install'] = install_estimate()
        result['steps']['shader_prep'] = 'not available (no --prepare-shaders in the host)'
        if '--boot-from' in o:
            result['steps']['first_boot'] = boot_numbers(o['--boot-from'])
    finally:
        RESULTS.mkdir(parents=True, exist_ok=True)
        dest = RESULTS / f'firstplay-{seq}-{stamp}.json'
        result['kept'] = '--keep' in flags
        dest.write_text(json.dumps(result, indent=1), encoding='utf-8')
        if '--keep' not in flags:
            shutil.rmtree(out, ignore_errors=True)
        print(json.dumps({'result': str(dest), **result['steps']}, default=str), flush=True)
    return 0 if result['steps'].get('build_exit') == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
