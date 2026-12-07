"""XN round 41: owned-copy adapter for the kn-03 rooms the hour-two chain reads (TZ_open.ROOMS: p1_acad, p1_eh01,
p1_eh04, p1_eh10, p1_eh09). New file; KN_rooms.py runs unchanged except for literal rebinding (XN_player_steps.run_main
pattern): its output kn-03 and its door-contact stage kn-contacts-01 go under ROOT, its room loop sees only the selected
rooms, the CE service rooms and the house are left to the full kn-rooms step, and its progress line goes to ROOT.
    XN_kn_owned.py stage [--root DIR] [--areas a,b,..]   -> ROOT/kn-03/<area> (+ fo-rooms.json for these areas)
    XN_kn_owned.py compare DIR                           <area>/manifest.json vs private/kn-03 (sha256)
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
TZ_AREAS = ('p1_acad', 'p1_eh01', 'p1_eh04', 'p1_eh10', 'p1_eh09')


def swaps(root, areas):
    return [
        ("FINAL = ce.PRIVATE / 'kn-03'", f"FINAL = Path(r'{root / 'kn-03'}')"),
        ("contacts = ce.PRIVATE / 'kn-contacts-01'", f"contacts = Path(r'{root / 'kn-contacts-01'}')"),
        ("    for room, area, original in checkpoints():",
         f"    for room, area, original in [c for c in checkpoints() if c[1] in {tuple(areas)!r}]:"),
        ("    for i in range(2, 6):", "    for i in ():"),
        ("    if not (FINAL/area).exists():\n        files = ka.staged('wc')", "    if False:\n        files = ka.staged('wc')"),
        ("    rows.append(row)\n    shared = {}", "    shared = {}"),
        ("Path('D:/Games/Paldea/temp/progress-KN.txt')", f"Path(r'{root / 'progress-KN.txt'}')"),
    ]


def stage(root=None, areas=TZ_AREAS):
    import W6C_build as w
    if root is not None:
        from XN_guard import scratch
        root = scratch(root)
    elif w.SV_SOURCE.game is None:
        raise SystemExit('fixture without --root would write next to the reference kn-03; give a scratch --root')
    else:
        root = w.SV_SOURCE.workspace(PRIVATE)
    root.mkdir(parents=True, exist_ok=True)
    src = (HERE / 'KN_rooms.py').read_text(encoding='utf-8')
    for a, b in swaps(root, areas):
        if src.count(a) != 1:
            raise SystemExit(f'KN_rooms.py: {a[:60]!r} not found once (builder changed)')
        src = src.replace(a, b)
    ns = {'__name__': 'XN_kn_rooms', '__file__': str(HERE / 'KN_rooms.py')}
    exec(compile(src, str(HERE / 'KN_rooms.py'), 'exec'), ns)
    rows = ns['final_stage']()
    return {'stage': str(root / 'kn-03'), 'areas': [r['area'] for r in rows]}


def compare(root, areas=TZ_AREAS):
    h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731
    out = {}
    for a in areas:
        new, ref = Path(root) / 'kn-03' / a / 'manifest.json', PRIVATE / 'kn-03' / a / 'manifest.json'
        out[a] = new.is_file() and h(new) == h(ref)
    out['identical'] = all(out[a] for a in areas)
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k: a[a.index(k) + 1] if k in a else None  # noqa: E731
    areas = tuple(opt('--areas').split(',')) if opt('--areas') else TZ_AREAS
    if a[:1] == ['stage']:
        print(json.dumps(stage(opt('--root') and Path(opt('--root')), areas)))
    elif a[:1] == ['compare'] and len(a) >= 2:
        print(json.dumps(compare(a[1], areas)))
    else:
        raise SystemExit(__doc__)
