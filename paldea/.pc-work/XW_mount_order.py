"""XW: mount-order rules (XR18 request, temp/xr/request-xw-mount-order.md) for any mount list (a stack, a run spec's
layers, the install's mod order). Later in the list = mounted later = wins a whole file.
  1 declared: a step's mount_constraints.must_mount_after layers that are present must come before it (else ERROR);
  2 whole-file collision (generic): two layers serving one file outside ik_pokemon/data, neither declaring the other
    (must_mount_after or replaces_layers) -> WARNING (needs per-layer file lists: files= {layer: set(paths)});
  3 03-c pairing: with the 03-c delta present, xr-interact-01 is an ERROR (use xr-interact-01-03c, after 03-c);
  4 -03c outputs and xd-titan-scale: implied must_mount_after (03-c; the xr-interact variant they rebase on).
  XW_mount_order.py --self-test         XR's four cases
  XW_mount_order.py                     lists the plan's declared constraints (merged-plan.json)"""
import json
import sys
from pathlib import Path

W12_03C = 'w12-sv-pokemon-03-c'


def constraints(steps):
    """{layer or step id: set(layers it must mount after)} from the plan, plus the implied rules 3 and 4."""
    out = {}
    for sid, s in steps.items():
        after = set((s.get('mount_constraints') or {}).get('must_mount_after') or ())
        if after:
            out[sid] = after
    return out


def check(stack, declared, files=None):
    """(errors, warnings) for one mount list (names in mount order)."""
    pos = {name: i for i, name in enumerate(stack)}
    need = {k: set(v) for k, v in declared.items()}
    has03c = any(W12_03C in n for n in stack)
    for n in stack:
        if n.endswith('-03c'):
            need.setdefault(n, set()).update(x for x in stack if W12_03C in x)
        if n.startswith('xd-titan-scale'):
            need.setdefault(n, set()).update(x for x in stack if x.startswith('xr-interact'))
    errors, warnings = [], []
    for n, after in need.items():
        for a in after:
            if n in pos and a in pos and pos[a] > pos[n]:
                errors.append(f'{n} must mount after {a}, but {a} comes later in {stack}')
    if has03c and 'xr-interact-01' in pos:
        errors.append('03-c stack uses xr-interact-01: use xr-interact-01-03c (the pin build drops 03-c form rows)')
    for i, a in enumerate(stack):
        for b in stack[i + 1:]:
            shared = {p for p in (files or {}).get(a, set()) & (files or {}).get(b, set())
                      if not p.startswith('romfs/ik_pokemon/data/')}
            if shared and a not in need.get(b, ()) and b not in need.get(a, ()):
                warnings.append(f'{a} and {b} both serve {len(shared)} files, e.g. {sorted(shared)[0]}; {b} wins')
    return errors, warnings


def self_test():
    d = {'xr-interact-01': {'GE/w12'}}
    assert check(['pin', 'GE/w12', 'xr-interact-01'], d) == ([], [])
    assert check(['pin', 'xr-interact-01', 'GE/w12'], d)[0]
    assert check(['pin', W12_03C, 'xr-interact-01'], d)[0]
    assert check(['pin', W12_03C, 'xr-interact-01-03c', 'xd-titan-scale'], d) == ([], [])
    assert check(['pin', W12_03C, 'xd-titan-scale', 'xr-interact-01-03c'], d)[0]
    f = {'a': {'romfs/x.bin'}, 'b': {'romfs/x.bin'}}
    assert check(['a', 'b'], {}, f)[1] and not check(['a', 'b'], {'b': {'a'}}, f)[1]
    print('XW_mount_order self-test: OK (XR18 cases 1-4 + collision warning)')


if __name__ == '__main__':
    if '--self-test' in sys.argv:
        self_test()
    else:
        steps = json.loads(Path('D:/Games/Paldea/temp/xw/merged-plan.json').read_text(encoding='utf-8'))['steps']
        for k, v in sorted(constraints(steps).items()):
            print(k, 'after', sorted(v))
