"""W24e: validate authored .trssp spring files against the conventions of Z-A's own 27 stock .trssp files.

    W24_springcheck.py stock            -> limits derived from stock (and every stock file checked against them)
    W24_springcheck.py pack <dir>...    -> check pack dirs (chars3/<key>, chars3s/<key>, a stage romfs, ...)
    W24_springcheck.py all [root]       -> check every <root>/*/romfs (default private/w24/chars3s)

A file passes when every rule in check() holds. Rules are the ones every stock file (with its own .trskl) obeys,
so `stock` must print 0 failures. Read-only; Python only, no game, lock or compiler.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W24_extract as X  # noqa: E402
import W24_secondary as S  # noqa: E402

# Upper bounds seen in stock (W24e, 27 files under ik_chara): kept as hard limits for authored files.
LIMITS = {'chains': 10, 'joints_per_chain': 13, 'joints_total': 26, 'colliders': 13, 'colliders_per_chain': 13,
          'collider_types': {2}, 'joint_slots': {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11},
          'chain_slots': {0, 1, 2, 3, 4, 5, 6, 7, 9, 10}, 'vend_slots': {0, 1, 2, 4, 5, 6, 7, 8, 10},
          'root_slots': {1, 2, 3, 4, 5, 6, 7, 8}, 'min_bone_len': 1e-3}


def check(ssp_raw, rig, limits=LIMITS):
    """-> list of problems (empty = pass)."""
    bad = []
    d = S.decode(ssp_raw, 'ssp_root')
    if set(d) - limits['root_slots']:
        bad.append(f'root slots {sorted(set(d) - limits["root_slots"])}')
    chains, colls = d.get(7, []), d.get(8, [])
    if len(chains) > limits['chains']:
        bad.append(f'{len(chains)} chains > {limits["chains"]}')
    if len(colls) > limits['colliders']:
        bad.append(f'{len(colls)} colliders > {limits["colliders"]}')
    for c in colls:
        if c.get(1) not in limits['collider_types']:
            bad.append(f'collider {c.get(0)} type {c.get(1)}')
        if c.get(2) not in rig.index:
            bad.append(f'collider {c.get(0)} bone {c.get(2)} not in skeleton')
        if not c.get(5, 0) > 0:
            bad.append(f'collider {c.get(0)} radius {c.get(5)}')
    seen, total = {}, 0
    for ci, c in enumerate(chains):
        js = c.get(1, [])
        total += len(js)
        tag = f'chain {ci} ({js[0][0] if js else "-"})'
        if not js:
            bad.append(f'{tag}: empty')
            continue
        if set(c) - limits['chain_slots']:
            bad.append(f'{tag}: slots {sorted(set(c) - limits["chain_slots"])}')
        if len(js) > limits['joints_per_chain']:
            bad.append(f'{tag}: {len(js)} joints > {limits["joints_per_chain"]}')
        if c.get(2) not in {j[0] for j in js} | {''}:
            bad.append(f'{tag}: name {c.get(2)} is not one of its joints')
        idx = c.get(10, [])
        if len(idx) > limits['colliders_per_chain'] or any(not 0 <= i < len(colls) for i in idx):
            bad.append(f'{tag}: collider indices {idx} (have {len(colls)})')
        if len(set(idx)) != len(idx):
            bad.append(f'{tag}: duplicate collider index')
        parents = {j.get(1, 0) for j in js[1:]}
        for i, j in enumerate(js):
            name, p = j.get(0), j.get(1, 0)
            if set(j) - limits['joint_slots']:
                bad.append(f'{tag}: {name} slots {sorted(set(j) - limits["joint_slots"])}')
            if name in seen:
                bad.append(f'{tag}: {name} also in chain {seen[name]}')
            seen[name] = ci
            if name not in rig.index:
                bad.append(f'{tag}: {name} not in skeleton')
                continue
            if i == 0:
                if p != -1:
                    bad.append(f'{tag}: first joint parent {p} != -1')
            elif not 0 <= p < i:
                bad.append(f'{tag}: {name} parent index {p} not before it')
            else:
                sp = rig.parent[rig.index[name]]
                if sp < 0 or rig.names[sp] != js[p][0]:
                    bad.append(f'{tag}: {name} chain parent {js[p][0]} != skeleton parent '
                               f'{rig.names[sp] if sp >= 0 else None}')
            if i == 0 and float((rig.t[rig.index[name]] ** 2).sum()) ** 0.5 < limits['min_bone_len']:
                bad.append(f'{tag}: root {name} zero-length bone')   # stock has one zero-length mid joint, no root
            if not j.get(2, 0) > 0:
                bad.append(f'{tag}: {name} radius {j.get(2)}')
        for i, j in enumerate(js):
            leaf = i not in parents
            if leaf != (11 in j) or leaf != (j.get(9) == 1):
                # stock has 13 non-leaf joints with a vend (a fork that also ends): allowed only with 9 == 1
                if not (11 in j and j.get(9) == 1):
                    bad.append(f'{tag}: {j.get(0)} leaf={leaf} vend={11 in j} flag9={j.get(9)}')
            if 11 in j:
                v = j[11]
                if v.get(0) != f'{j.get(0)}_vend' or v.get(1, 0) != -1 or set(v) - limits['vend_slots']:
                    bad.append(f'{tag}: {j.get(0)} vend {v.get(0)} {sorted(v)}')
                if v.get(0) in rig.index:
                    bad.append(f'{tag}: vend {v.get(0)} is a real joint')
    for ci, c in enumerate(chains):
        root = c[1][0][0] if c.get(1) else None
        if root in rig.index:
            i, hops = rig.parent[rig.index[root]], 0
            while i >= 0 and hops < 512:
                if rig.names[i] in seen:
                    bad.append(f'chain {ci} ({root}): hangs under spring joint {rig.names[i]} '
                               f'(chain {seen[rig.names[i]]})')
                    break
                i, hops = rig.parent[i], hops + 1
            if hops >= 512:
                bad.append(f'chain {ci} ({root}): skeleton parent cycle')
    if total > limits['joints_total']:
        bad.append(f'{total} joints > {limits["joints_total"]}')
    return bad


def stock():
    rows, fails = [], 0
    for p in sorted((X.ZA_ROOT / 'ik_chara').rglob('*_base.trssp')):
        stem = p.name[:9]
        skl = list((X.ZA_ROOT / 'ik_chara').glob(f'model_*/**/{p.parent.name}/{stem}.trskl')) or \
            list((X.ZA_ROOT / 'ik_chara').glob(f'model_*/**/{stem}.trskl'))
        if not skl:
            rows.append({'file': p.name, 'skipped': 'no skeleton'})
            continue
        bad = check(p.read_bytes(), S.rig_of(skl[0].read_bytes()))
        fails += bool(bad)
        rows.append({'file': p.name, 'bad': bad[:4]})
    return fails, rows


def pack(d):
    """Check every *_base.trssp in a pack / stage romfs against its controller's model skeleton."""
    d = Path(d)
    romfs = d / 'romfs' if (d / 'romfs').is_dir() else d
    out = []
    for ssp in sorted(romfs.glob('ik_chara/motion_uq/*/*_base.trssp')):
        folder, stem = ssp.parent.name, ssp.name[:9]
        skl = romfs / 'ik_chara' / 'model_uq' / folder / f'{stem}.trskl'
        if not skl.is_file():
            out.append({'file': ssp.name, 'bad': ['no skeleton in pack']})
            continue
        out.append({'file': ssp.name, 'bad': check(ssp.read_bytes(), S.rig_of(skl.read_bytes()))})
    return out


if __name__ == '__main__':
    mode, *args = sys.argv[1:]
    if mode == 'stock':
        fails, rows = stock()
        for r in rows:
            if r.get('bad') or r.get('skipped'):
                print(json.dumps(r))
        print(json.dumps({'stock_files': len(rows), 'failures': fails}))
    elif mode == 'pack':
        for a in args:
            for r in pack(a):
                print(json.dumps({'pack': Path(a).name, **r}))
    elif mode == 'all':
        root = Path(args[0]) if args and not args[0].startswith('--') else X.W24 / 'chars3s'
        n = fails = 0
        for d in sorted(p for p in root.iterdir() if (p / 'romfs').is_dir()):
            man = d / 'pack-manifest.json'
            authored = None
            if man.is_file():
                authored = bool((json.loads(man.read_text(encoding='utf-8')).get('v3') or {}).get('springs'))
            if '--authored' in args and authored is False:
                continue
            for r in pack(d):
                n += 1
                if r['bad']:
                    fails += 1
                    print(json.dumps({'pack': d.name, **r})[:600])
        print(json.dumps({'root': str(root), 'files': n, 'failures': fails}))
