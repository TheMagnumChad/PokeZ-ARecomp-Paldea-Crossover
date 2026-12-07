"""XT round 30: one wild layer for Paldea + Kitakami + Blueberry (each XT/W5D layer replaces the whole spawn and zone
tables, so they cannot be stacked; this merges them).
  1. AO_merge_tables.py ao-merge-NN <layers>: the three row-keyed spawn tables (encount 'id', spawner 'id', transform
     'Name'); stock rows must be untouched, additions must not collide. Dry run on 06k2 + dk2k2 + db2k2 (round 30):
     0 stock changes, 0 conflicts, added encount 3052 / spawner 20954 / transform 84287.
  2. the two row-keyed zone tables (field_wild_zone_array 'zoneID', wild_zone 'zoneId'): stock rows + every layer's
     added rows by key; the same key with different content is a conflict.
  3. scenes: union of every layer's .trscn (Paldea p1_wrlv, Kitakami p1_dk1b, Blueberry p1_db2b roots are disjoint);
     the same path with different bytes is a conflict. Hard links, nothing copied.
Output: private/<OUT> (XT layer: romfs/ + <OUT>.json files table) + private/w5/ao-merge-NN (step 1's own output).
Run as a slot job (spec: `slotspec`, ~3-5 min: 40 s table merge + encode + ~1,650 links).
Usage: XT_merge_world.py build OUT ao-merge-NN LAYER... | slotspec
"""
import json, os, subprocess, sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
ZONES = {'fwz': 'zoneID', 'wzd': 'zoneId'}
DEFAULT = ('xt-world-01', 'ao-merge-08', ['xt-city-spawns-06k2', 'xt-city-spawns-dk2k2', 'xt-city-spawns-db2k2'])


def zone_merge(layer_files):
    import W5R_build as w5r
    from W9_flat_write import encode
    out = {}
    for key, field in ZONES.items():
        logical = w5r.TABLE_PATHS[key] + '.bin'
        schema, tree, raw = w5r.table(key)
        stock = list(w5r.rows_of(tree))
        known = {r[field]: r for r in stock}
        added, conflicts = {}, []
        for name, files in layer_files:
            if logical not in files:
                continue
            for r in w5r.rows_of(schema.decode(files[logical].read_bytes(), enum_names=False)):
                k = r[field]
                if k in known:
                    if r != known[k]:
                        conflicts.append((name, key, k, 'stock row edited'))
                elif k in added and added[k][1] != r:
                    conflicts.append((name, key, k, f'differs from {added[k][0]}'))
                else:
                    added.setdefault(k, (name, r))
        assert not conflicts, conflicts[:5]
        rows = [r for _, r in added.values()]
        w5r.rows_of(tree).extend(rows)
        body = encode(schema, tree)
        assert w5r.rows_of(schema.decode(body, enum_names=False)) == stock + rows, key
        out[logical] = body
        print(key, 'stock', len(stock), 'added', sorted(added))
    return out


def build(out_name, merge_rev, layers):
    import XT_version_check as V
    out = PRIV / out_name
    assert not out.exists(), out
    r = subprocess.run([sys.executable, '-B', 'AO_merge_tables.py', merge_rev, *[str(PRIV / l) for l in layers]], cwd=HERE)
    assert r.returncode == 0, 'AO_merge_tables blocked: see its AO_merge_report.json'
    import AO_merge_tables as M
    tables = M.read_layer(PRIV / 'w5' / merge_rev / merge_rev)
    layer_files = [(l, V.files_of(l)) for l in layers]
    bodies = dict(tables)
    bodies.update(zone_merge(layer_files))
    links, rows = {}, {}
    for name, files in layer_files:
        for rel, p in files.items():
            if not rel.endswith('.trscn'):
                continue
            if rel in links:
                assert sha256(p.read_bytes()).digest() == sha256(links[rel].read_bytes()).digest(), ('scene clash', rel)
                continue
            links[rel] = p
    for rel, body in bodies.items():
        t = out / 'romfs' / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(body)
        rows[rel] = {'sha256': sha256(body).hexdigest(), 'bytes': len(body)}
    for rel, p in links.items():
        t = out / 'romfs' / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        os.link('\\\\?\\' + str(p.resolve()), t)
        rows[rel] = {'sha256': sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size}
    (out / f'{out_name}.json').write_text(json.dumps({
        'name': out_name, 'src': 'XT_merge_world.py', 'from_layers': layers, 'ao_merge': merge_rev,
        'note': 'Paldea + Kitakami + Blueberry wild/town spawns in one layer (merged tables, union of scenes). '
                'Proposal, unmounted.', 'files': rows}, indent=0))
    print(out, len(rows), 'files')
    r = subprocess.run([sys.executable, '-B', 'XT_version_check.py', out_name], cwd=HERE)   # Paldea lines
    sys.exit(r.returncode)


def slotspec():
    p = Path('D:/Games/Paldea/temp/xt/slot/XT_world-01-spec.json')
    assert not p.exists(), p
    out, rev, layers = DEFAULT
    p.write_text(json.dumps({
        'label': out,
        'purpose': f'XT round 30 (static, no game launch): {" + ".join(layers)} -> private/{out} through '
                   f'AO_merge_tables ({rev}) + zone-table merge + scene union, then XT_version_check (fails on any '
                   'Paldea exclusive line with zero points). New folders only.',
        'cwd': HERE.as_posix(), 'timeout_seconds': 1800,
        'command': [sys.executable.replace('\\', '/'), '-B', 'XT_merge_world.py', 'build', out, rev, *layers],
        'env': {'PYTHONIOENCODING': 'utf-8'}}, indent=1))
    print(p)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'slotspec':
        slotspec()
    else:
        build(a[1], a[2], a[3:])
