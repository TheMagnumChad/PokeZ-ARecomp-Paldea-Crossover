"""VX: ONE shared Z-A build that every test and the user's manual play launch against (design: VX_shared_build.md).

  VX_shared_build.py --seed LABEL [LABEL ...]  trace passing run trees' hardlinks back to their sealed stages -> VX_manifest.json
  VX_shared_build.py --plan                    layer -> revision per mod, and conflicts (same path in two layers: first wins)
  VX_shared_build.py --build                   link store/<mod>@<key> (new dirs only) + point data/mods/<mod> junctions at them
  VX_shared_build.py --check                   static verify: manifest, host, junctions, sampled links, deletable store entries
  import VX_shared_build; VX_shared_build.attach(data_dir)   (test runner: junction the shared mods + make an overlay mod)

Precedence matches the host (runtime/services/fs.c layer_init): a mod's layers are listed first-wins; mods load in
settings mods_order then name order, at most 15. Nothing here copies bytes: store entries are hardlinks to the sealed
stages (or to a passing run's mount-time files, captured once under generated/). Static: no game, host or compiler runs.
"""
import ctypes
import hashlib
import json
import os
import re
import sys
import time
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / 'VX_manifest.json'
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
QA = PRIVATE / 'unified-za-qa'
ROOT = Path('D:/Games/Paldea/shared-build')
TEMP = Path('D:/Games/Paldea/temp/vx')
ACTIVE = Path('D:/Games/Paldea/temp/native-test-active.json')
MANUAL_ACTIVE = Path('D:/Games/Paldea/temp/manual-play-active.json')
GAME_LIB = PRIVATE / 'unified-za-host-01/data/extracted/lasgame.dll'
OVERLAY = 'test-overlay'
MAX_MODS = 15   # fs.c names[15]
SKIP_SIBLING = re.compile(r'/(unified-za-qa|scratch/runs|shared-build/store)/', re.I)


def log(msg):
    TEMP.mkdir(parents=True, exist_ok=True)
    with open(Path('D:/Games/Paldea/temp/progress-VX.txt'), 'a', encoding='utf-8') as f:
        f.write(time.strftime('%H:%M ') + msg + '\n')


# ------------------------------------------------------------------------------------------------ hardlink names
_k32 = ctypes.WinDLL('kernel32', use_last_error=True)
_k32.FindFirstFileNameW.restype = wintypes.HANDLE
_k32.FindFirstFileNameW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPWSTR]
_k32.FindNextFileNameW.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD), wintypes.LPWSTR]
_k32.FindClose.argtypes = [wintypes.HANDLE]
_INVALID = wintypes.HANDLE(-1).value


def link_names(path):
    """Every path of this file on its volume (forward slashes, drive letter of `path`)."""
    drive = str(path)[:2]
    buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
    h = _k32.FindFirstFileNameW(str(path), 0, ctypes.byref(n), buf)
    if h == _INVALID or h is None:
        return []
    out = []
    try:
        while True:
            out.append((drive + buf.value).replace('\\', '/'))
            n.value = 1024
            if not _k32.FindNextFileNameW(h, ctypes.byref(n), buf):
                break
    finally:
        _k32.FindClose(h)
    return out


def walk(top):
    """Relative file paths (forward slashes) under top; does not descend into junctions/symlinks."""
    top = str(top)
    stack, out = [top], []
    while stack:
        d = stack.pop()
        with os.scandir(d) as it:
            for e in it:
                if e.is_dir(follow_symlinks=False) and not e.is_junction():
                    stack.append(e.path)
                elif e.is_file(follow_symlinks=False):
                    out.append(os.path.relpath(e.path, top).replace('\\', '/'))
    return out


# ------------------------------------------------------------------------------------------------ seed
def seed_run(label):
    """Per mod of a passing run: the stage dirs its files are hardlinked from (greedy cover, winners first) and the
    files that exist only in run trees (written at mount time; captured into generated/ by --build)."""
    # The game run itself must be clean; a post-run log check may still fail (rf-open-b1-uj3: MH boot-gate line
    # missing, yet the lead verified Nemona's dialogue from its captures), so the profile status is only reported.
    rec = json.loads((QA / label / 'receipt.json').read_text(encoding='utf-8'))
    assert rec.get('exit_code') == 0 and rec.get('staged_romfs_mounted') and rec.get('game_render_series_complete'), \
        f'{label}: game run not clean'
    prof = json.loads((PRIVATE / 'runs' / label / 'profile.json').read_text(encoding='utf-8'))
    print(f'  {label}: game receipt clean, profile status {prof.get("status")}')
    mods_dir = QA / label / 'data/mods'
    result = {}
    for mod in sorted(os.listdir(mods_dir)):
        files = walk(mods_dir / mod)
        # shortcut: link_names() on every file took >10 min (stage files have hundreds of run-tree siblings), so only
        # the first file of each directory is traced to find candidate stage dirs; then all files match by file id.
        ids, generated, by_src = {}, [], {}
        for rel in files:
            st = os.stat(mods_dir / mod / rel)
            if st.st_nlink == 1:
                generated.append(rel)
            else:
                ids[rel] = st.st_ino

        def trace(rel):
            me = (mods_dir / mod / rel).as_posix()
            return {n[:-len(rel) - 1] for n in link_names(me) if n.lower() != me.lower()
                    and not SKIP_SIBLING.search(n) and n.lower().endswith('/' + rel.lower())}
        firsts = {}
        for rel in ids:
            firsts.setdefault(rel.rsplit('/', 1)[0], rel)
        cands = set().union(*map(trace, firsts.values())) if firsts else set()
        by_ino = {}
        for s in cands:
            for r in walk(s):
                try:
                    by_ino.setdefault(os.stat(f'{s}/{r}').st_ino, set()).add((s, r))
                except OSError:
                    pass
        for rel, ino in ids.items():
            hits = {s for s, r in by_ino.get(ino, ()) if r.lower() == rel.lower()} or trace(rel)
            if not hits:
                generated.append(rel)   # linked only to other run trees: mount-written there too
            for s in hits:
                by_src.setdefault(s, set()).add(rel)
        chosen, left = [], set(files) - set(generated)
        while left:   # greedy cover: fewest layers that explain every linked file
            s = max(by_src, key=lambda k: len(by_src[k] & left))
            got = by_src[s] & left
            chosen.append({'layer': Path(s).parent.name + '/' + Path(s).name, 'src': s, 'files_won': len(got)})
            left -= got
        layers = []
        if generated:
            layers.append({'layer': f'generated:{label}', 'src': (ROOT / 'generated' / label / mod).as_posix(),
                           'capture_from': (mods_dir / mod).as_posix(), 'files_won': len(generated)})
            lst = TEMP / f'gen-{label}-{mod}.txt'
            lst.write_text('\n'.join(generated) + '\n', encoding='utf-8')
            layers[-1]['files_list'] = lst.as_posix()
            # Run trees get cleaned up within hours (uj3/up03 vanished mid-seed), so the mount-written files are
            # hardlinked out NOW into a new dir (adds 0 bytes, touches nothing existing).
            gen = Path(layers[-1]['src'])
            if not gen.is_dir():
                tmp = Path(str(gen) + '.tmp')
                for rel in generated:
                    (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
                    if not (tmp / rel).exists():
                        os.link(mods_dir / mod / rel, tmp / rel)
                tmp.rename(gen)
        result[mod] = layers + chosen
        log(f'seed {label} {mod}: {len(chosen)} layers {len(generated)} generated'); print(f'  {label} {mod}: {len(files)} files, {len(chosen)} stage layers, {len(generated)} mount-written')
    return result


def seed(labels):
    TEMP.mkdir(parents=True, exist_ok=True)
    mods = {}
    for label in labels:   # earlier label = higher precedence when two runs disagree
        for mod, layers in seed_run(label).items():
            have = {l['src'].lower() for l in mods.get(mod, [])}
            mods.setdefault(mod, []).extend(l for l in layers if l['src'].lower() not in have)
    old = json.loads(MANIFEST.read_text(encoding='utf-8')) if MANIFEST.exists() else {}
    man = {'root': ROOT.as_posix(), 'host': old.get('host', 'auto'), 'seeded_from': labels, 'mods_order': [OVERLAY],
           'mods': mods, 'pending': old.get('pending', [])}
    MANIFEST.write_text(json.dumps(man, indent=1) + '\n', encoding='utf-8')
    log(f'seed {labels}: {sum(len(v) for v in mods.values())} layers over {len(mods)} mods -> {MANIFEST.name}')


# ------------------------------------------------------------------------------------------------ plan
def load():
    man = json.loads(MANIFEST.read_text(encoding='utf-8'))
    assert len(man['mods']) + 1 <= MAX_MODS, f'{len(man["mods"])} mods + overlay exceeds the host limit {MAX_MODS}'
    return man


def layer_files(layer):
    if 'files_list' in layer:
        return Path(layer['files_list']).read_text(encoding='utf-8').split()
    return walk(layer['src']) if Path(layer['src']).is_dir() else []


def resolve(layers, files_of):
    """rel -> winning layer index (first wins) and the conflicts: paths held by >1 layer with different files."""
    win, conflicts = {}, {}
    for i, layer in enumerate(layers):
        for rel in files_of(i):
            if rel not in win:
                win[rel] = i
            else:
                conflicts.setdefault((win[rel], i), []).append(rel)
    return win, conflicts


def _selftest():
    w, c = resolve([0, 1, 2], lambda i: [['a', 'b'], ['b', 'c'], ['c']][i])
    assert w == {'a': 0, 'b': 0, 'c': 1} and c == {(0, 1): ['b'], (1, 2): ['c']}


def same_file(a, b):
    try:
        sa, sb = os.stat(a), os.stat(b)
    except OSError:
        return False
    if (sa.st_dev, sa.st_ino) == (sb.st_dev, sb.st_ino):
        return True
    import filecmp   # two runs' mount-written copies are separate files with often identical bytes
    return sa.st_size == sb.st_size and filecmp.cmp(a, b, shallow=False)


def plan(quiet=False):
    _selftest()
    man = load()
    report = {'mods': {}, 'missing': []}
    for mod, layers in man['mods'].items():
        lists = [layer_files(l) for l in layers]
        for l, fs in zip(layers, lists):
            if not fs and 'capture_from' not in l:
                report['missing'].append(f'{mod}: {l["src"]}')
        win, conflicts = resolve(layers, lambda i: lists[i])
        real = {}
        for (a, b), rels in conflicts.items():   # a path the two layers share by hardlink is no conflict
            base = lambda l: l['capture_from'] if 'capture_from' in l and not Path(l['src']).is_dir() else l['src']
            diff = [r for r in rels if not same_file(f'{base(layers[a])}/{r}', f'{base(layers[b])}/{r}')]
            if diff:
                real[f'{layers[a]["layer"]} > {layers[b]["layer"]}'] = {'count': len(diff), 'sample': diff[:5]}
        report['mods'][mod] = {'layers': [f'{l["layer"]}  ({l["src"]})' for l in layers], 'files': len(win),
                               'conflicts': real}
    TEMP.mkdir(parents=True, exist_ok=True)
    (TEMP / 'plan.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    if not quiet:
        for mod, r in report['mods'].items():
            print(f'{mod}: {len(r["layers"])} layers, {r["files"]} files, '
                  f'{sum(c["count"] for c in r["conflicts"].values())} conflicting paths')
            for k, c in list(r['conflicts'].items())[:3]:
                print(f'   wins: {k}  x{c["count"]}  e.g. {c["sample"][0][-90:]}')
        print(f'pending (not in the shared build yet): {len(man.get("pending", []))}; missing srcs: {report["missing"][:3]}')
        print(f'full report: {(TEMP / "plan.json").as_posix()}')
    return man, report


# ------------------------------------------------------------------------------------------------ build
def host():
    """Newest za-mh-N host whose build receipt passed and whose build run passed and released."""
    best = None
    for d in PRIVATE.glob('za-mh-*'):
        m = re.fullmatch(r'za-mh-(\d+)', d.name)
        r = d / 'receipt.json'
        if not m or not r.is_file() or not (d / 'lasrecomp.exe').is_file():
            continue
        if json.loads(r.read_bytes()).get('passed') is not True:
            continue
        runs = [p / 'profile.json' for p in (PRIVATE / 'runs').glob(f'mh-{m[1]}*') if re.fullmatch(rf'mh-{m[1]}[a-z]{{0,2}}', p.name)]
        if any(p.is_file() and json.loads(p.read_bytes()).get('status') == 'passed' for p in runs):
            best = max(best or (0, None), (int(m[1]), d / 'lasrecomp.exe'))
    return best[1] if best else None


def key(layers):
    return hashlib.sha1(json.dumps([l['src'] for l in layers]).encode()).hexdigest()[:10]


def native_active():
    if not ACTIVE.exists():
        return False
    try:
        pid = json.loads(ACTIVE.read_text(encoding='utf-8'))['pid']
    except (OSError, ValueError, KeyError):
        return True
    h = _k32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
    if h:
        _k32.CloseHandle(h)
    return bool(h)


def junction(link, target):
    import _winapi
    if os.path.lexists(link):
        assert Path(link).is_junction(), f'{link} exists and is not a junction; not touching it'
        os.rmdir(link)   # removes the junction only, never the target
    _winapi.CreateJunction(str(target), str(link))


def build():
    man, report = plan(quiet=True)
    assert not report['missing'], f'missing layer sources: {report["missing"][:5]}'
    active = native_active()
    store = ROOT / 'store'
    store.mkdir(parents=True, exist_ok=True)
    entries = {}
    for mod, layers in man['mods'].items():
        for l in layers:   # mount-written files of a seed run: hardlink them out before the run tree is cleaned
            if 'capture_from' in l and not Path(l['src']).is_dir():
                tmp = Path(l['src'] + '.tmp')
                for rel in layer_files(l):
                    (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
                    os.link(f'{l["capture_from"]}/{rel}', tmp / rel)
                tmp.rename(l['src'])
        dest = store / f'{mod}@{key(layers)}'
        entries[mod] = dest
        if dest.is_dir():
            continue
        tmp, done = Path(str(dest) + '.tmp'), set()
        assert not tmp.exists(), f'{tmp} left over from an interrupted build; delete it and rerun'
        for l in layers:
            for rel in layer_files(l):
                if rel not in done:
                    (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
                    os.link(f'{l["src"]}/{rel}', tmp / rel)
                    done.add(rel)
        tmp.rename(dest)
        log(f'build: {dest.name} {len(done)} links')
    h = host() if man.get('host', 'auto') == 'auto' else Path(man['host'])
    current = {'mods': {m: p.as_posix() for m, p in entries.items()}, 'mods_order': man['mods_order'],
               'host': h.as_posix() if h else None, 'game_lib': GAME_LIB.as_posix(), 'built': time.strftime('%Y-%m-%d %H:%M')}
    if active:
        (ROOT / 'next.json').write_text(json.dumps(current, indent=1), encoding='utf-8')
        print('native test active: store entries added, junctions NOT switched (rerun --build when idle); see next.json')
        return
    data_mods = ROOT / 'data/mods'
    data_mods.mkdir(parents=True, exist_ok=True)
    for e in os.scandir(data_mods):
        if e.name not in entries:
            assert e.is_junction(), f'{e.path} is not a junction; not touching it'
            os.rmdir(e.path)
    for mod, dest in entries.items():
        junction(data_mods / mod, dest)
    (ROOT / 'current.json').write_text(json.dumps(current, indent=1), encoding='utf-8')
    (ROOT / 'current-host.txt').write_text(str(h).replace('/', '\\') if h else '', encoding='utf-8')
    log(f'build: current.json {len(entries)} mods, host {h}')
    print(f'shared build ready: {ROOT} ({len(entries)} mods, host {h})')


# ------------------------------------------------------------------------------------------------ runner hook
def attach(data):
    """For a test's data dir: junction every shared mod (as of current.json at run start) and create the empty
    overlay mod the test writes ONLY its own changed files into. Returns the overlay's romfs dir. The test's
    settings.ini must say `mods_order = test-overlay` so the overlay wins. Delete the run with detach() first."""
    cur = json.loads((ROOT / 'current.json').read_text(encoding='utf-8'))
    mods = Path(data) / 'mods'
    mods.mkdir(parents=True, exist_ok=True)
    for mod, dest in cur['mods'].items():
        junction(mods / mod, dest)
    (mods / OVERLAY / 'romfs').mkdir(parents=True, exist_ok=True)
    return mods / OVERLAY / 'romfs'


def detach(data):
    for e in os.scandir(Path(data) / 'mods'):
        if e.is_junction():
            os.rmdir(e.path)


# ------------------------------------------------------------------------------------------------ check
def check():
    _selftest()
    man = load()
    problems = []
    for mod, layers in man['mods'].items():
        for l in layers:
            if not Path(l['src']).is_dir() and not Path(l.get('capture_from', '-')).is_dir():
                problems.append(f'{mod}: source gone: {l["src"]}')
    h = host() if man.get('host', 'auto') == 'auto' else Path(man['host'])
    print(f'manifest: {len(man["mods"])} mods, {sum(len(v) for v in man["mods"].values())} layers, '
          f'{len(man.get("pending", []))} pending; host {h}')
    if not GAME_LIB.is_file():
        problems.append(f'game library missing: {GAME_LIB}')
    cur_p = ROOT / 'current.json'
    if not cur_p.exists():
        print('not built yet (run --build when no native test is active)')
    else:
        cur = json.loads(cur_p.read_text(encoding='utf-8'))
        for mod, layers in man['mods'].items():
            want = (ROOT / 'store' / f'{mod}@{key(layers)}').as_posix()
            if cur['mods'].get(mod) != want:
                problems.append(f'{mod}: built from an older manifest (rerun --build)')
            link = ROOT / 'data/mods' / mod
            if not link.is_junction() or Path(os.readlink(link)).as_posix().lstrip('/?') .lower() != want.lower():
                problems.append(f'{mod}: data/mods junction wrong')
            sample = walk(want)[::997][:50] if Path(want).is_dir() else []
            if any(os.stat(f'{want}/{r}').st_nlink < 2 for r in sample):
                problems.append(f'{mod}: store holds a physical copy (nlink 1)')
        live = set(cur['mods'].values())
        stale = [p.name for p in (ROOT / 'store').iterdir() if p.as_posix() not in live]
        print(f'deletable store entries (no current junction; check no live run uses them): {stale[:10]}')
    for p in problems[:15]:
        print('  PROBLEM', p)
    print('check:', 'ok' if not problems else f'{len(problems)} problems')
    return 0 if not problems else 1


def main(argv):
    if argv[:1] == ['--seed'] and argv[1:]:
        seed(argv[1:])
    elif argv == ['--plan']:
        plan()
    elif argv == ['--build']:
        build()
    elif argv == ['--check']:
        return check()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
