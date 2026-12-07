"""VT14: League delta with the stock pre-battle call (Fix 21) -> private/vt14-league-delta-pbc1. Static, ~1.5 MB copy.

vt7-league-delta-01 (registered at the gap by VT7_league_registry) was cut from the tf7 DK release, before Fix 21: its
vxpatch trigger_map_t2 'append' rows (14 League talk rows, 134 battle calls, kind 1) carry no
{"code":22,"params":["PokemonCenterEvent","W25C_vs"]} before the code-23 battle, so every gym leader / E4 / Champion /
rival in the candidate tier would start without the call that made a23h/jl01 battles work. This copies the stage
unchanged except that file, where the call is inserted before each kind-1 code-23 not already preceded by it
(the W6C_build tf21 wrap). vt7-league-delta-01 is not touched.

  VT14_league_pbc.py build    write private/vt14-league-delta-pbc1 (refuses if it exists)
  VT14_league_pbc.py check    every file equal to vt7-league-delta-01 except the trigger json; its rows minus the call
                              equal the old rows; every kind-1 battle call is preceded by the pre-battle call
Register it with VT14_league_registry.py (the VT7 registry steps under the new name).
"""
import copy
import json
import shutil
import sys
from hashlib import sha256
from pathlib import Path

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SRC, OUT = PRIV / 'vt7-league-delta-01', PRIV / 'vt14-league-delta-pbc1'
TRIG = 'vxpatch/ik_event/bin/trigger/map/trigger_map_t2.bin.json'
PRE = {'code': 22, 'params': ['PokemonCenterEvent', 'W25C_vs']}


def wrap(rows):
    rows, n = copy.deepcopy(rows), 0
    for r in rows:
        if r.get('kind') != 1:
            continue
        for br in r.get('branches') or []:
            for cl in br['cmds']:
                i = 0
                while i < len(cl):
                    if cl[i].get('code') == 23 and (i == 0 or cl[i - 1] != PRE):
                        cl.insert(i, copy.deepcopy(PRE))
                        n += 1
                        i += 1
                    i += 1
    return rows, n


def strip(rows):
    rows = copy.deepcopy(rows)
    for r in rows:
        for br in r.get('branches') or []:
            for cl in br['cmds']:
                cl[:] = [c for j, c in enumerate(cl) if not (c == PRE and j + 1 < len(cl) and cl[j + 1].get('code') == 23)]
    return rows


def files(root):
    return {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}


def build():
    if OUT.exists():
        raise SystemExit(f'REFUSED: {OUT} exists')
    tmp = OUT.with_name(OUT.name + '.tmp')
    if tmp.exists():
        raise SystemExit(f'REFUSED: leftover {tmp}; remove it by hand (real folder, no links)')
    shutil.copytree(SRC, tmp)                        # real copies, no links
    t = tmp / TRIG
    doc = json.loads(t.read_text(encoding='utf-8'))
    doc['append'], n = wrap(doc['append'])
    t.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding='utf-8')
    m = json.loads((tmp / 'manifest.json').read_text(encoding='utf-8'))
    m['vt14'] = {'from': SRC.name, 'pre_battle_calls_added': n, 'call': PRE,
                 'source_trigger_sha256': sha256((SRC / TRIG).read_bytes()).hexdigest()}
    (tmp / 'manifest.json').write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding='utf-8')
    tmp.rename(OUT)
    print(f'{OUT.name}: {n} pre-battle calls added')
    return check()


def check():
    a, b = files(SRC), files(OUT)
    other = sorted(k for k in a.keys() | b.keys() if k not in (TRIG, 'manifest.json') and a.get(k) != b.get(k))
    old = json.loads((SRC / TRIG).read_text(encoding='utf-8'))['append']
    new = json.loads((OUT / TRIG).read_text(encoding='utf-8'))['append']
    calls = [(cl[i - 1] if i else None) for r in new if r.get('kind') == 1 for br in r.get('branches') or []
             for cl in br['cmds'] for i, c in enumerate(cl) if c.get('code') == 23]
    ok = not other and strip(new) == old and calls and all(c == PRE for c in calls)
    print(f'{OUT.name}: other files differing {len(other)} {other[:3]}, rows-minus-call == old {strip(new) == old}, '
          f'kind-1 battle calls {len(calls)} all preceded {all(c == PRE for c in calls)} -> {"OK" if ok else "FAIL"}')
    return 0 if ok else 1


if __name__ == '__main__':
    cmd = sys.argv[1:2]
    if cmd == ['build']:
        raise SystemExit(build())
    if cmd == ['check']:
        raise SystemExit(check())
    raise SystemExit(__doc__)
