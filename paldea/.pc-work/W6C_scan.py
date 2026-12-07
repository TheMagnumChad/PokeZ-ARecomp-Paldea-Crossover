"""W6C (Claude, T3 child): scan W9's private Z-A ik_event extraction for rows naming given ids, or dump the
first rows of one table. Usage: W6C_scan.py find ID [ID...] | W6C_scan.py head REL [N]. Read-only."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_flat import guess
from W6C_tables import strings

BIN = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w9\za\files\ik_event\bin')


def rows(path):
    try:
        g = guess(path.read_bytes(), depth=10)
    except Exception:
        return []
    s0 = g.get('s0') if isinstance(g, dict) else None
    return s0.get('items', []) if isinstance(s0, dict) else []


if __name__ == '__main__':
    mode, *args = sys.argv[1:]
    if mode == 'census':
        args = None
    if args is None:
        pass
    elif mode == 'find':
        for path in sorted(BIN.rglob('*.bin')):
            for r in rows(path):
                ss = list(strings(r))
                if any(a in s for a in args for s in ss):
                    print(path.relative_to(BIN).as_posix(), json.dumps(r)[:900])
    else:
        rel, n = args[0], int(args[1]) if len(args) > 1 else 40
        rr = rows(BIN / rel)
        print(len(rr))
        for r in rr[:n]:
            print(json.dumps(r)[:300])


def commands(o, code):
    """Yield parameter lists of every command table {s0: code, s1: [..]} at any depth."""
    if isinstance(o, dict):
        if o.get('s0') == code and isinstance(o.get('s1'), dict) and 'items' in o['s1']:
            yield o['s1']['items']
        for v in o.values():
            yield from commands(v, code)
    elif isinstance(o, list):
        for v in o:
            yield from commands(v, code)


def kind(r):
    t = r.get('s0', {}).get('_table', {}) if isinstance(r.get('s0'), dict) else {}
    k, p = t.get('s0'), t.get('s1', {})
    return (k if isinstance(k, int) else 'odd'), (p.get('items') if isinstance(p, dict) else None)


def census(code):
    from collections import Counter
    c, ex = Counter(), {}
    for path in sorted(BIN.rglob('*.bin')):
        if 'trigger' not in path.as_posix():
            continue
        for r in rows(path):
            got = list(commands(r, code))
            if got:
                k, p = kind(r)
                c[k] += 1
                ex.setdefault(k, []).append((path.name, p, got[:2]))
    for k, n in c.most_common():
        print(k, n, json.dumps(ex[k][:3])[:600])


if __name__ == '__main__' and sys.argv[1] == 'census':
    census(int(sys.argv[2]))
