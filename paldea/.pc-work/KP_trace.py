"""KP: trace the Tera Type change chef in Violet blua (static). `dump` writes all string constants per prototype to D:/Games/Paldea/temp/kp/."""
import json, re, sys
from pathlib import Path
OUT = Path('D:/Games/Paldea/temp/kp'); OUT.mkdir(parents=True, exist_ok=True)

def protos():
    import HH_lua54 as L
    import W25_inventory as I
    from W25A_auction import read_dynamic
    from W9_archive import Game
    from sv_source import fixture_or_selected
    with Game('sv', source=fixture_or_selected()) as game:
        main = I.lua_strings(game)[0]
        dyn = read_dynamic(game)
    return {'main': L.load(main), 'dyn': L.load(dyn)}, L

def dump():
    P, L = protos()
    for name, f in P.items():
        rows = []
        for path, g in L.walk(f):
            ks = [k for k in g.k if isinstance(k, str)]
            rows.append({'path': path, 'line': getattr(g, 'line', None), 'k': ks})
        (OUT / f'{name}_strings.json').write_text(json.dumps(rows), encoding='utf-8')
        print(name, len(rows))

if __name__ == '__main__':
    if sys.argv[1:] == ['dump']: dump()

def disasm(which, paths, outname):
    P, L = protos()
    f = P[which]
    out = []
    for path, g in L.walk(f):
        if path in paths:
            out.append(f'=== {which} {path} line {g.line} ===')
            out += L.dis(g)
    (OUT / outname).write_text('\n'.join(out), encoding='utf-8')
    print(len(out))

if __name__ == '__main__' and sys.argv[1:2] == ['dis']:
    disasm(sys.argv[2], set(sys.argv[3].split(',')), sys.argv[4])


def gem_rows(L, g):
    """The 19 chef table rows [gemType, SV item, select label, TYPENAME label] from the Const init prototype."""
    import re
    d = L.dis(g)
    start = next(i for i, x in enumerate(d) if "'S10C30E20FF72D2CF'" in x)
    rows, cur, last = [], {}, None
    for x in d[start:]:
        m = re.search(r"LOADK .*'(gemType|itemId|msgLavelName|msgLavelTypeName)'", x)
        if m:
            last = m.group(1)
            continue
        m = re.search(r"LOADI .* k\d  (-?\d+)", x)
        if m and last in ('gemType', 'itemId'):
            cur[last] = int(m.group(1))
            last = None
            continue
        m = re.search(r"LOADK .*'(sub_011_takara_select_\d+|TYPENAME_\d+)'", x)
        if m and last in ('msgLavelName', 'msgLavelTypeName'):
            cur[last] = m.group(1)
            last = None
            if 'msgLavelTypeName' in cur and len(cur) == 4:
                rows.append([cur['gemType'], cur['itemId'], cur['msgLavelName'], cur['msgLavelTypeName']])
                cur = {}
                if len(rows) == 19:
                    break
    return rows
